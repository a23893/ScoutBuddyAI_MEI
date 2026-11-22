from functools import lru_cache

from sqlalchemy import Table

from app.database.connection import Base, engine


@lru_cache
def get_player_stats_table() -> Table:
    """The player_stats table (one row per player_squad_id).

    It has about 140 metric columns, so it is read from the database
    instead of being described column by column.
    """
    return Table("player_stats", Base.metadata, autoload_with=engine)
