import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { OfficerShell } from '@/components/layouts';
import { Landing, Login, NotFound, ReportPage } from '@/pages/publicPages';
import {
  Analytics,
  CaseDetails,
  CasesPage,
  CctvPage,
  Dashboard,
  MatchDetails,
  MatchesPage,
  Notifications,
  Profile,
  RegisterPage,
  Surveillance,
} from '@/pages/officerPages';
import { MapDashboard } from '@/pages/mapPage';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/report" element={<ReportPage />} />
        <Route path="/officer/login" element={<Login />} />
        <Route path="/officer" element={<OfficerShell />}>
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="register" element={<RegisterPage />} />
          <Route path="cases" element={<CasesPage />} />
          <Route path="cases/:id" element={<CaseDetails />} />
          <Route path="matches" element={<MatchesPage />} />
          <Route path="matches/:id" element={<MatchDetails />} />
          <Route path="map" element={<MapDashboard />} />
          <Route path="cctv" element={<CctvPage />} />
          <Route path="surveillance" element={<Surveillance />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="notifications" element={<Notifications />} />
          <Route path="profile" element={<Profile />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
