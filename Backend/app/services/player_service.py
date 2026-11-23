from sqlalchemy import Select, case, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AmbiguousPlayerError, InvalidRequestError, NotFoundError
from app.core.text import search_key
from app.models.competition_model import Competition
from app.models.player_model import Player
from app.models.player_squad_model import PlayerSquad
from app.models.player_stats_model import get_player_stats_table
from app.models.squad_model import Squad
from app.schemas.ai_query_schema import StatCondition
from app.schemas.player_schema import (
    PlayerDetail, PlayerEntry, PlayerListItem, PlayerListResponse, PlayerSquadInfo, PlayerStatistics, Position,
)
from app.schemas.percentile_schema import PlayerPercentilesResponse, StatisticPercentile


class PlayerService:
    def __init__(self, db: Session):
        self.db = db

    def list_players(self, page: int, page_size: int, search: str | None = None,
                     position: Position | None = None, competition: str | None = None,
                     squad: str | None = None, nation: str | None = None, min_age: int | None = None,
                     max_age: int | None = None, min_minutes: int | None = None,
                     sort_by_minutes: bool = False, statistics: list[StatCondition] | None = None,
                     sort_by: str | None = None, descending: bool = True,
                     include_statistics: list[str] | None = None) -> PlayerListResponse:
        """List players.

        sort_by is a column of the list (see SORTABLE_COLUMNS) or of the player_stats table, highest first unless
        descending is False. include_statistics adds those player_stats columns to every item.
        """
        conditions = []
        if search:
            conditions.append(Player.player_name_search.contains(search_key(search), autoescape=True))
        if position:  # the position can be the first or the second one (MFFW is a midfielder and a forward)
            conditions.append(or_(PlayerSquad.pos_primary == position.value, PlayerSquad.pos_secondary == position.value))
        if competition:
            conditions.append(Competition.competition_name == competition)
        if squad:
            conditions.append(Squad.squad_name == squad)
        if nation:
            conditions.append(Player.nation_code == nation.upper())
        if min_age is not None:
            conditions.append(PlayerSquad.age >= min_age)
        if max_age is not None:
            conditions.append(PlayerSquad.age <= max_age)
        if min_minutes is not None:
            conditions.append(PlayerSquad.minutes >= min_minutes)

        conditions += self._statistic_conditions(statistics or [])

        total = self.db.scalar(self._joined(func.count()).where(*conditions))
        if sort_by:
            column = self._sortable_column(sort_by)
            order = (column.desc() if descending else column.asc(), Player.player_name, PlayerSquad.minutes.desc())
        elif sort_by_minutes:
            order = (PlayerSquad.minutes.desc(), Player.player_name)
        else:
            order = (Player.player_name, PlayerSquad.minutes.desc())
        extra = [self._statistic_column(name) for name in include_statistics or []]
        query = (self._joined(PlayerSquad, Player, Squad, Competition, *extra).where(*conditions)
                 .order_by(*order).limit(page_size).offset((page - 1) * page_size))
        items = []
        for row in self.db.execute(query).all():
            entry = self._to_entry(*row[:4])
            values = {column.name: float(value) for column, value in zip(extra, row[4:])}
            items.append(PlayerListItem(**entry.model_dump(), statistics=values))
        return PlayerListResponse(total=total, page=page, page_size=page_size, items=items)

    def get_player(self, player_id: str) -> PlayerDetail:
        player = self.db.get(Player, player_id)
        if player is None:
            raise NotFoundError(f"Player {player_id} not found")

        query = (self._joined(PlayerSquad, Squad, Competition)
                 .where(PlayerSquad.player_id == player_id).order_by(PlayerSquad.minutes.desc()))
        squads = [
            PlayerSquadInfo(
                squad_id=squad.squad_id, squad_name=squad.squad_name,
                competition_name=competition.competition_name, position=ps.pos_raw,
                position_primary=ps.pos_primary, position_secondary=ps.pos_secondary or None,
                age=ps.age, matches_played=ps.matches_played, starts=ps.starts,
                minutes=ps.minutes, nineties=float(ps.nineties),
            )
            for ps, squad, competition in self.db.execute(query).all()
        ]
        return PlayerDetail(player_id=player.player_id, player_name=player.player_name,
                            nation_code=player.nation_code, birth_year=player.birth_year, squads=squads)

    def get_statistic_names(self) -> list[str]:
        return [column.name for column in get_player_stats_table().c if column.name != "player_squad_id"]

    def find_entries_with_statistics(self, statistics: list[StatCondition]) -> set[tuple[str, str]]:
        """(player_id, squad_id) of every player entry that fulfils all the statistic conditions."""
        query = self._joined(Player.player_id, Squad.squad_id).where(*self._statistic_conditions(statistics))
        return {(player_id, squad_id) for player_id, squad_id in self.db.execute(query)}

    def get_competition_names(self) -> list[str]:
        return list(self.db.scalars(select(Competition.competition_name).order_by(Competition.competition_name)))

    def get_squad_names(self) -> list[str]:
        return list(self.db.scalars(select(Squad.squad_name).order_by(Squad.squad_name)))

    def get_nation_codes(self) -> set[str]:
        return set(self.db.scalars(select(Player.nation_code).distinct()))

    def resolve_player_id(self, name: str) -> str:
        """Find the player_id from a name. An exact name wins over a partial match."""
        key = search_key(name)
        players = self.db.scalars(select(Player).where(Player.player_name_search == key)).all()
        if not players:
            partial = Player.player_name_search.contains(key, autoescape=True)
            players = self.db.scalars(select(Player).where(partial).limit(10)).all()
        if not players:
            raise NotFoundError(f"No player found for '{name}'")
        if len(players) > 1:
            raise AmbiguousPlayerError(name, [
                {"player_id": p.player_id, "player_name": p.player_name,
                 "nation_code": p.nation_code, "birth_year": p.birth_year}
                for p in players])
        return players[0].player_id

    def get_player_by_name(self, name: str) -> PlayerDetail:
        return self.get_player(self.resolve_player_id(name))

    def get_statistics_by_name(self, name: str, squad_id: str | None = None) -> PlayerStatistics:
        return self.get_statistics(self.resolve_player_id(name), squad_id)

    def get_entry(self, player_id: str, squad_id: str | None = None) -> tuple[str, PlayerEntry]:
        """Return (player_squad_id, entry) for the given squad, or for the squad with most minutes."""
        query = self._joined(PlayerSquad, Player, Squad, Competition).where(PlayerSquad.player_id == player_id)
        if squad_id:
            query = query.where(PlayerSquad.squad_id == squad_id)
        row = self.db.execute(query.order_by(PlayerSquad.minutes.desc()).limit(1)).first()
        if row is None:
            where = f" at squad {squad_id}" if squad_id else ""
            raise NotFoundError(f"Player {player_id} not found{where}")
        return row[0].player_squad_id, self._to_entry(*row)

    def get_entries(self, player_squad_ids: list[str]) -> dict[str, PlayerEntry]:
        query = self._joined(PlayerSquad, Player, Squad, Competition).where(
            PlayerSquad.player_squad_id.in_(player_squad_ids))
        return {row[0].player_squad_id: self._to_entry(*row) for row in self.db.execute(query).all()}

    def get_statistics(self, player_id: str, squad_id: str | None = None) -> PlayerStatistics:
        player_squad_id, entry = self.get_entry(player_id, squad_id)
        return PlayerStatistics(
            player_id=entry.player_id, player_name=entry.player_name, squad_id=entry.squad_id,
            squad_name=entry.squad_name, competition_name=entry.competition_name, minutes=entry.minutes,
            statistics=self.get_statistic_values(player_squad_id),
        )

    def get_percentiles(self, player_id: str, squad_id: str | None, statistics: list[str],
                        position: Position | None = None) -> PlayerPercentilesResponse:
        """Percentile of the player in each statistic, among players of a position with enough minutes.

        The position is the primary position of the player unless another one is given (for example the
        secondary position, to see the player compared with players of that position).
        """
        table = get_player_stats_table()
        unknown = [name for name in statistics if name == "player_squad_id" or name not in table.c]
        if unknown:
            raise InvalidRequestError(f"Unknown statistics: {', '.join(unknown)}")

        player_squad_id, player = self.get_entry(player_id, squad_id)
        position = position.value if position else player.position_primary.value
        group = (PlayerSquad.pos_primary == position, PlayerSquad.minutes >= settings.min_training_minutes)

        percentiles = {}
        for name in statistics:
            column = table.c[name]
            value = self.db.scalar(select(column).where(table.c.player_squad_id == player_squad_id))
            count, below, equal = self.db.execute(
                select(func.count(), func.sum(case((column < value, 1), else_=0)),
                       func.sum(case((column == value, 1), else_=0)))
                .select_from(PlayerSquad).join(table, table.c.player_squad_id == PlayerSquad.player_squad_id)
                .where(*group)).one()
            # Players with the same value share the middle rank, like in the role model.
            percentile = (below + equal / 2) / count * 100 if count else 0.0
            percentiles[name] = StatisticPercentile(value=float(value), percentile=round(float(percentile), 1))

        reference_size = self.db.scalar(
            select(func.count()).select_from(PlayerSquad).where(*group))
        return PlayerPercentilesResponse(
            player=player, reference_size=reference_size, percentiles=percentiles,
            reference_group=f"{position} players with at least {settings.min_training_minutes} minutes")

    def get_percentiles_by_name(self, name: str, squad_id: str | None, statistics: list[str],
                                position: Position | None = None) -> PlayerPercentilesResponse:
        return self.get_percentiles(self.resolve_player_id(name), squad_id, statistics, position)

    def get_statistic_values(self, player_squad_id: str, columns: list[str] | None = None) -> dict[str, float]:
        """Statistics of one player_squad_id: all metric columns, or only the given ones."""
        table = get_player_stats_table()
        if columns:
            selected = [table.c[name] for name in columns]
        else:
            selected = [column for column in table.c if column.name != "player_squad_id"]
        row = self.db.execute(select(*selected).where(table.c.player_squad_id == player_squad_id)).first()
        if row is None:
            raise NotFoundError(f"No statistics found for {player_squad_id}")
        return {name: float(value) for name, value in row._mapping.items()}

    @staticmethod
    def _statistic_column(name: str):
        """A column of the player_stats table, by name. Unknown names are refused."""
        table = get_player_stats_table()
        if name == "player_squad_id" or name not in table.c:
            raise InvalidRequestError(f"Unknown statistic: {name}")
        return table.c[name]

    def _sortable_column(self, name: str):
        """Column to sort the list by: one of the columns of the list, or any statistic."""
        sortable = {
            "player_name": Player.player_name, "squad_name": Squad.squad_name,
            "competition_name": Competition.competition_name, "nation_code": Player.nation_code,
            "pos_primary": PlayerSquad.pos_primary, "pos_secondary": PlayerSquad.pos_secondary,
            "age": PlayerSquad.age, "minutes": PlayerSquad.minutes,
            "matches_played": PlayerSquad.matches_played, "starts": PlayerSquad.starts,
        }
        return sortable[name] if name in sortable else self._statistic_column(name)

    @staticmethod
    def _statistic_conditions(statistics: list[StatCondition]) -> list:
        table = get_player_stats_table()
        return [table.c[c.statistic] >= c.value if c.operator == ">=" else table.c[c.statistic] <= c.value
                for c in statistics]

    @staticmethod
    def _joined(*columns) -> Select:
        stats = get_player_stats_table()
        return (select(*columns).select_from(PlayerSquad)
                .join(stats, stats.c.player_squad_id == PlayerSquad.player_squad_id)
                .join(Player, Player.player_id == PlayerSquad.player_id)
                .join(Squad, Squad.squad_id == PlayerSquad.squad_id)
                .join(Competition, Competition.competition_id == Squad.competition_id))

    @staticmethod
    def _to_entry(ps: PlayerSquad, player: Player, squad: Squad, competition: Competition) -> PlayerEntry:
        return PlayerEntry(
            player_id=player.player_id, player_name=player.player_name, nation_code=player.nation_code,
            birth_year=player.birth_year, squad_id=squad.squad_id, squad_name=squad.squad_name,
            competition_name=competition.competition_name, position=ps.pos_raw,
            position_primary=ps.pos_primary, age=ps.age, minutes=ps.minutes,
        )
