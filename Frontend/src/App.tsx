import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/layout/Layout'
import { ChatProvider } from './context/ChatContext'
import { SettingsProvider } from './context/SettingsContext'
import { ChatPage } from './pages/ChatPage'
import { ComparePage } from './pages/ComparePage'
import { InfoPage } from './pages/InfoPage'
import { PlayerDetailsPage } from './pages/PlayerDetailsPage'
import { PlayersPage } from './pages/PlayersPage'

export default function App() {
  return (
    <SettingsProvider>
      <ChatProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<Navigate to="/players" replace />} />
              <Route path="players" element={<PlayersPage />} />
              <Route path="player" element={<PlayerDetailsPage />} />
              <Route path="player/:playerId" element={<PlayerDetailsPage />} />
              <Route path="compare" element={<ComparePage />} />
              <Route path="chat" element={<ChatPage />} />
              <Route path="info" element={<InfoPage />} />
              <Route path="*" element={<Navigate to="/players" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ChatProvider>
    </SettingsProvider>
  )
}
