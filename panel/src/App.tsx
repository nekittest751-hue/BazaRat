import { Navigate, Route, Routes } from "react-router-dom";
import Shell from "./components/Shell";
import BuildFactory from "./pages/BuildFactory";
import Dashboard from "./pages/Dashboard";
import FileManager from "./pages/FileManager";
import Login from "./pages/Login";
import Stealer from "./pages/Stealer";
import TerminalPage from "./pages/Terminal";
import { useAuth } from "./store/auth";

export default function App() {
  const token = useAuth((s) => s.token);
  if (!token) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/agent/:id" element={<TerminalPage />} />
        <Route path="/stealer" element={<Stealer />} />
        <Route path="/files" element={<FileManager />} />
        <Route path="/build" element={<BuildFactory />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
