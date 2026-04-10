import { Routes, Route, NavLink } from "react-router-dom";
import { Upload, Search, Wand2, FolderOpen } from "lucide-react";
import IngestPage from "./pages/IngestPage";
import AnalyzePage from "./pages/AnalyzePage";
import GeneratePage from "./pages/GeneratePage";

const navItems = [
  { path: "/", label: "Ingest", icon: Upload },
  { path: "/analyze", label: "Analyze", icon: Search },
  { path: "/generate", label: "Generate", icon: Wand2 },
];

function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <FolderOpen className="w-7 h-7 text-indigo-400" />
            <h1 className="text-xl font-bold tracking-tight">
              RAG Test Assistant
            </h1>
          </div>
          <nav className="flex gap-1">
            {navItems.map(({ path, label, icon: Icon }) => (
              <NavLink
                key={path}
                to={path}
                end={path === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-indigo-600 text-white"
                      : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
                  }`
                }
              >
                <Icon className="w-4 h-4" />
                {label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-8">
        <Routes>
          <Route path="/" element={<IngestPage />} />
          <Route path="/analyze" element={<AnalyzePage />} />
          <Route path="/generate" element={<GeneratePage />} />
        </Routes>
      </main>

      <footer className="border-t border-gray-800 py-4 text-center text-xs text-gray-600">
        RAG Test Automation Assistant v1.0
      </footer>
    </div>
  );
}

export default App;
