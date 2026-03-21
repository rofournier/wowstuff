import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Header } from "./components/Header";
import { BuildDetail } from "./pages/BuildDetail";
import { Home } from "./pages/Home";

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen flex flex-col">
        <Header />
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/build/:classSlug/:specSlug/:role" element={<BuildDetail />} />
            <Route path="/build/:classSlug/:specSlug" element={<BuildDetail />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <footer className="border-t border-wow-border/50 py-6 text-center text-xs text-slate-600">
          Fan showcase · data from your WoW BIS API · not affiliated with Blizzard
        </footer>
      </div>
    </BrowserRouter>
  );
}
