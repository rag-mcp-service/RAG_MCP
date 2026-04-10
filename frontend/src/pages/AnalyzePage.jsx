import { useState, useEffect } from "react";
import { Search, Loader2, AlertCircle, FolderTree, BookOpen } from "lucide-react";
import ConventionCard from "../components/ConventionCard";
import { analyzeProject, listProjects } from "../api";

function AnalyzePage() {
  const [projectName, setProjectName] = useState("");
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    listProjects()
      .then((data) => {
        const projs = data.projects || [];
        setProjects(projs);
        if (projs.length > 0 && !projectName) {
          setProjectName(projs[0].name);
        }
      })
      .catch(() => {});
  }, []);

  const handleAnalyze = async () => {
    if (!projectName) return;
    setLoading(true);
    setError(null);
    setAnalysis(null);

    try {
      const data = await analyzeProject(projectName);
      setAnalysis(data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Analysis failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold mb-2">Analyze Conventions</h2>
        <p className="text-gray-400">
          Analyze the ingested framework to extract naming conventions, method
          patterns, and folder structure.
        </p>
      </div>

      <div className="flex gap-4 items-end">
        <div className="flex-1">
          <label className="block text-sm font-medium text-gray-300 mb-1.5">
            Select Project
          </label>
          <select
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">-- Select a project --</option>
            {projects.map((p) => (
              <option key={p.name} value={p.name}>
                {p.name} ({p.chunk_count} chunks)
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={handleAnalyze}
          disabled={!projectName || loading}
          className="flex items-center gap-2 px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" /> Analyzing...
            </>
          ) : (
            <>
              <Search className="w-4 h-4" /> Analyze
            </>
          )}
        </button>
      </div>

      {loading && (
        <div className="text-center py-12">
          <Loader2 className="w-8 h-8 animate-spin mx-auto text-indigo-400 mb-3" />
          <p className="text-gray-400">
            Analyzing framework conventions with Claude... This may take a
            minute.
          </p>
        </div>
      )}

      {error && (
        <div className="bg-red-900/20 border border-red-700/50 rounded-xl p-5">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-400 mt-0.5" />
            <p className="text-red-300">{error}</p>
          </div>
        </div>
      )}

      {analysis && (
        <div className="space-y-8">
          {/* Style Guide Summary */}
          <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-6">
            <div className="flex items-center gap-2 mb-3">
              <BookOpen className="w-5 h-5 text-indigo-400" />
              <h3 className="text-lg font-semibold">Style Guide Summary</h3>
            </div>
            <p className="text-gray-300 whitespace-pre-wrap leading-relaxed">
              {analysis.style_guide_summary}
            </p>
          </div>

          {/* Naming Conventions */}
          {analysis.naming_conventions?.length > 0 && (
            <div>
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <span className="w-2 h-2 bg-indigo-400 rounded-full"></span>
                Naming Conventions
              </h3>
              <div className="grid gap-4 md:grid-cols-2">
                {analysis.naming_conventions.map((conv, i) => (
                  <ConventionCard key={i} convention={conv} />
                ))}
              </div>
            </div>
          )}

          {/* Method Patterns */}
          {analysis.method_patterns?.length > 0 && (
            <div>
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <span className="w-2 h-2 bg-emerald-400 rounded-full"></span>
                Method Patterns
              </h3>
              <div className="grid gap-4 md:grid-cols-2">
                {analysis.method_patterns.map((conv, i) => (
                  <ConventionCard key={i} convention={conv} />
                ))}
              </div>
            </div>
          )}

          {/* Folder Structure */}
          {analysis.folder_structure &&
            Object.keys(analysis.folder_structure).length > 0 && (
              <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-6">
                <div className="flex items-center gap-2 mb-4">
                  <FolderTree className="w-5 h-5 text-yellow-400" />
                  <h3 className="text-lg font-semibold">Folder Structure</h3>
                </div>
                {analysis.folder_structure.description && (
                  <p className="text-gray-400 mb-4">
                    {analysis.folder_structure.description}
                  </p>
                )}
                {analysis.folder_structure.directories && (
                  <div className="space-y-2 mb-4">
                    {Object.entries(analysis.folder_structure.directories).map(
                      ([dir, desc]) => (
                        <div
                          key={dir}
                          className="flex items-start gap-3 text-sm"
                        >
                          <code className="bg-gray-800 text-yellow-300 px-2 py-0.5 rounded font-mono shrink-0">
                            {dir}
                          </code>
                          <span className="text-gray-400">{desc}</span>
                        </div>
                      )
                    )}
                  </div>
                )}
                {analysis.folder_structure.file_placement_rules?.length > 0 && (
                  <div>
                    <p className="text-sm font-medium text-gray-300 mb-2">
                      File Placement Rules:
                    </p>
                    <ul className="space-y-1">
                      {analysis.folder_structure.file_placement_rules.map(
                        (rule, i) => (
                          <li
                            key={i}
                            className="text-sm text-gray-400 flex items-center gap-2"
                          >
                            <span className="w-1.5 h-1.5 bg-gray-600 rounded-full shrink-0" />
                            {rule}
                          </li>
                        )
                      )}
                    </ul>
                  </div>
                )}
              </div>
            )}
        </div>
      )}
    </div>
  );
}

export default AnalyzePage;
