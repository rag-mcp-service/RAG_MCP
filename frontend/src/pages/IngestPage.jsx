import { useState, useEffect } from "react";
import { Upload, FolderInput, Loader2, CheckCircle2, AlertCircle, Trash2 } from "lucide-react";
import FileUploader from "../components/FileUploader";
import { uploadFramework, ingestFromPath, listProjects, deleteProject } from "../api";

function IngestPage() {
  const [mode, setMode] = useState("upload");
  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");
  const [files, setFiles] = useState([]);
  const [directoryPath, setDirectoryPath] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [projects, setProjects] = useState([]);

  useEffect(() => {
    listProjects()
      .then((data) => setProjects(data.projects || []))
      .catch(() => {});
  }, [result]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      let data;
      if (mode === "upload") {
        data = await uploadFramework(projectName, description, files);
      } else {
        data = await ingestFromPath(projectName, directoryPath, description);
      }
      setResult(data);
      setFiles([]);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Upload failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (name) => {
    if (!window.confirm(`Delete project "${name}" and all its data?`)) return;
    try {
      await deleteProject(name);
      setProjects((prev) => prev.filter((p) => p.name !== name));
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Delete failed");
    }
  };

  const isValid =
    projectName.trim() &&
    (mode === "upload" ? files.length > 0 : directoryPath.trim());

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold mb-2">Ingest Framework</h2>
        <p className="text-gray-400">
          Upload your automation framework source code and documentation so the
          system can learn its conventions.
        </p>
      </div>

      {projects.length > 0 && (
        <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-4">
          <h3 className="text-sm font-medium text-gray-400 mb-2">
            Existing Projects
          </h3>
          <div className="flex flex-wrap gap-2">
            {projects.map((p) => (
              <span
                key={p.name}
                className="inline-flex items-center gap-1.5 text-sm bg-gray-800 text-gray-300 px-3 py-1 rounded-lg group"
              >
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                {p.name}
                <span className="text-gray-500">({p.chunk_count} chunks)</span>
                <button
                  onClick={() => handleDelete(p.name)}
                  className="ml-1 text-gray-600 hover:text-red-400 opacity-0 group-hover:opacity-100 transition-opacity"
                  title={`Delete ${p.name}`}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </span>
            ))}
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1.5">
              Project Name *
            </label>
            <input
              type="text"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              placeholder="e.g., my-selenium-framework"
              className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1.5">
              Description
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Brief description of the framework"
              className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          </div>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setMode("upload")}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              mode === "upload"
                ? "bg-indigo-600 text-white"
                : "bg-gray-800 text-gray-400 hover:text-gray-200"
            }`}
          >
            <Upload className="w-4 h-4" /> Upload Files
          </button>
          <button
            type="button"
            onClick={() => setMode("path")}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              mode === "path"
                ? "bg-indigo-600 text-white"
                : "bg-gray-800 text-gray-400 hover:text-gray-200"
            }`}
          >
            <FolderInput className="w-4 h-4" /> Local Path
          </button>
        </div>

        {mode === "upload" ? (
          <FileUploader files={files} onFilesChange={setFiles} />
        ) : (
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1.5">
              Local Directory Path *
            </label>
            <input
              type="text"
              value={directoryPath}
              onChange={(e) => setDirectoryPath(e.target.value)}
              placeholder="e.g., C:\Projects\my-framework or /home/user/framework"
              className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent font-mono text-sm"
            />
            <p className="text-xs text-gray-500 mt-1">
              The directory will be scanned recursively for code and documentation files.
            </p>
          </div>
        )}

        <button
          type="submit"
          disabled={!isValid || loading}
          className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" /> Processing...
            </>
          ) : (
            <>
              <Upload className="w-4 h-4" /> Ingest Framework
            </>
          )}
        </button>
      </form>

      {result && (
        <div className="bg-emerald-900/20 border border-emerald-700/50 rounded-xl p-5">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 mt-0.5" />
            <div>
              <p className="font-medium text-emerald-300">{result.message}</p>
              <div className="mt-2 grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-400">Project:</span>{" "}
                  <span className="text-gray-200">{result.project_name}</span>
                </div>
                <div>
                  <span className="text-gray-400">Files processed:</span>{" "}
                  <span className="text-gray-200">{result.file_count}</span>
                </div>
                <div>
                  <span className="text-gray-400">Total chunks:</span>{" "}
                  <span className="text-gray-200">{result.total_chunks}</span>
                </div>
              </div>
            </div>
          </div>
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
    </div>
  );
}

export default IngestPage;
