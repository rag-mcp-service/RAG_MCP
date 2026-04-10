import { useState, useEffect } from "react";
import {
  Wand2,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Sparkles,
  ChevronDown,
  ChevronUp,
  Lock,
  Eye,
  EyeOff,
  Globe,
} from "lucide-react";
import CodePreview from "../components/CodePreview";
import { generateTest, listProjects, detectUrls, detectLoginInfo } from "../api";

function GeneratePage() {
  const [projectName, setProjectName] = useState("");
  const [projects, setProjects] = useState([]);
  const [testDescription, setTestDescription] = useState("");
  const [additionalContext, setAdditionalContext] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingStage, setLoadingStage] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const [pageUrl, setPageUrl] = useState("");
  const [detectedUrls, setDetectedUrls] = useState([]);
  const [showLogin, setShowLogin] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [loginConfig, setLoginConfig] = useState({
    login_url: "",
    login_username: "",
    login_password: "",
    username_selector: "",
    password_selector: "",
    submit_selector: "",
  });
  const [loginAutoDetected, setLoginAutoDetected] = useState(false);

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

  useEffect(() => {
    if (!projectName) return;

    detectUrls(projectName)
      .then((data) => setDetectedUrls(data.urls || []))
      .catch(() => setDetectedUrls([]));

    detectLoginInfo(projectName)
      .then((data) => {
        if (data.detected) {
          setLoginConfig({
            login_url: data.login_url || "",
            login_username: data.login_username || "",
            login_password: data.login_password || "",
            username_selector: data.username_selector || "",
            password_selector: data.password_selector || "",
            submit_selector: data.submit_selector || "",
          });
          setLoginAutoDetected(true);
          setShowLogin(true);
        } else {
          setLoginAutoDetected(false);
        }
      })
      .catch(() => setLoginAutoDetected(false));
  }, [projectName]);

  const handleGenerate = async () => {
    if (!projectName || !testDescription.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);

    if (pageUrl.trim()) {
      setLoadingStage("Scraping page for real locators...");
    } else {
      setLoadingStage("Generating test code...");
    }

    try {
      const data = await generateTest(
        projectName,
        testDescription,
        additionalContext,
        pageUrl,
        loginConfig
      );
      setResult(data);
    } catch (err) {
      setError(
        err.response?.data?.detail || err.message || "Generation failed"
      );
    } finally {
      setLoading(false);
      setLoadingStage("");
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold mb-2">Generate Test Code</h2>
        <p className="text-gray-400">
          Describe your test case in natural language. Provide a page URL and
          the system will automatically scrape real element locators and use
          them in the generated code.
        </p>
      </div>

      <div className="space-y-4">
        {/* Project selector */}
        <div>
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

        {/* Test description */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1.5">
            Test Case Description *
          </label>
          <textarea
            value={testDescription}
            onChange={(e) => setTestDescription(e.target.value)}
            placeholder="Describe the test case in natural language. For example: 'Test that a user can log in with valid email and password, sees the dashboard, and can log out successfully.'"
            rows={5}
            className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-y"
          />
        </div>

        {/* Page URL */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1.5">
            <Globe className="w-4 h-4 inline mr-1 -mt-0.5" />
            Page URL{" "}
            <span className="text-gray-500 font-normal">
              (optional -- will auto-scrape real locators)
            </span>
          </label>
          <input
            type="text"
            value={pageUrl}
            onChange={(e) => setPageUrl(e.target.value)}
            placeholder="https://your-app.com/page-to-test"
            className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono text-sm"
          />
          {detectedUrls.length > 0 && (
            <div className="mt-1.5">
              <span className="text-xs text-gray-500">
                Detected from framework:
              </span>
              <div className="flex flex-wrap gap-1 mt-1">
                {detectedUrls.slice(0, 8).map((url) => (
                  <button
                    key={url}
                    type="button"
                    onClick={() => setPageUrl(url)}
                    className="text-xs bg-gray-800 text-cyan-300 px-2 py-0.5 rounded hover:bg-gray-700 font-mono truncate max-w-xs"
                    title={url}
                  >
                    {url}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Login config (collapsible) */}
        <div>
          <button
            type="button"
            onClick={() => setShowLogin(!showLogin)}
            className="flex items-center gap-2 text-sm text-gray-400 hover:text-gray-200 transition-colors"
          >
            <Lock className="w-3.5 h-3.5" />
            Login configuration
            {loginAutoDetected && (
              <span className="inline-flex items-center gap-1 text-xs bg-emerald-900/40 text-emerald-300 px-2 py-0.5 rounded ml-1">
                <CheckCircle2 className="w-3 h-3" />
                auto-detected from framework
              </span>
            )}
            {showLogin ? (
              <ChevronUp className="w-3.5 h-3.5" />
            ) : (
              <ChevronDown className="w-3.5 h-3.5" />
            )}
          </button>

          {showLogin && (
            <div className="mt-3 space-y-3">
              {loginAutoDetected && (
                <p className="text-xs text-gray-500 italic">
                  Pre-filled from your framework code. Edit any value to
                  override.
                </p>
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-gray-500 mb-1">
                    Login Page URL
                  </label>
                  <input
                    type="text"
                    value={loginConfig.login_url}
                    onChange={(e) =>
                      setLoginConfig({
                        ...loginConfig,
                        login_url: e.target.value,
                      })
                    }
                    placeholder="https://your-app.com/login"
                    className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">
                      Username
                    </label>
                    <input
                      type="text"
                      value={loginConfig.login_username}
                      onChange={(e) =>
                        setLoginConfig({
                          ...loginConfig,
                          login_username: e.target.value,
                        })
                      }
                      placeholder="user@email.com"
                      className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">
                      Password
                    </label>
                    <div className="relative">
                      <input
                        type={showPassword ? "text" : "password"}
                        value={loginConfig.login_password}
                        onChange={(e) =>
                          setLoginConfig({
                            ...loginConfig,
                            login_password: e.target.value,
                          })
                        }
                        placeholder="********"
                        className="w-full px-3 py-2 pr-9 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
                      >
                        {showPassword ? (
                          <EyeOff className="w-4 h-4" />
                        ) : (
                          <Eye className="w-4 h-4" />
                        )}
                      </button>
                    </div>
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-1">
                    Username field selector{" "}
                    <span className="text-gray-600">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={loginConfig.username_selector}
                    onChange={(e) =>
                      setLoginConfig({
                        ...loginConfig,
                        username_selector: e.target.value,
                      })
                    }
                    placeholder='input[name="username"]'
                    className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-1">
                    Password field selector{" "}
                    <span className="text-gray-600">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={loginConfig.password_selector}
                    onChange={(e) =>
                      setLoginConfig({
                        ...loginConfig,
                        password_selector: e.target.value,
                      })
                    }
                    placeholder='input[name="password"]'
                    className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-xs text-gray-500 mb-1">
                    Submit button selector{" "}
                    <span className="text-gray-600">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={loginConfig.submit_selector}
                    onChange={(e) =>
                      setLoginConfig({
                        ...loginConfig,
                        submit_selector: e.target.value,
                      })
                    }
                    placeholder='button[type="submit"]'
                    className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Additional Context */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1.5">
            Additional Context{" "}
            <span className="text-gray-500">(optional)</span>
          </label>
          <textarea
            value={additionalContext}
            onChange={(e) => setAdditionalContext(e.target.value)}
            placeholder="Any extra details: specific assertions, special setup requirements..."
            rows={3}
            className="w-full px-4 py-2.5 bg-gray-900 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-y"
          />
        </div>

        <button
          onClick={handleGenerate}
          disabled={!projectName || !testDescription.trim() || loading}
          className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" /> {loadingStage || "Generating..."}
            </>
          ) : (
            <>
              <Wand2 className="w-4 h-4" /> Generate Test Code
            </>
          )}
        </button>
      </div>

      {loading && (
        <div className="text-center py-12">
          <Loader2 className="w-8 h-8 animate-spin mx-auto text-indigo-400 mb-3" />
          <p className="text-gray-400">{loadingStage || "Working..."}</p>
          {pageUrl.trim() && (
            <p className="text-gray-500 text-xs mt-2">
              The page will be scraped for real locators before generating code.
            </p>
          )}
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

      {result && (
        <div className="space-y-6">
          {result.reasoning && (
            <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles className="w-4 h-4 text-yellow-400" />
                <h3 className="font-semibold text-gray-200">
                  Design Reasoning
                </h3>
              </div>
              <p className="text-gray-400 text-sm whitespace-pre-wrap">
                {result.reasoning}
              </p>
            </div>
          )}

          {result.conventions_applied?.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-gray-400 mb-2">
                Conventions Applied:
              </h3>
              <div className="flex flex-wrap gap-2">
                {result.conventions_applied.map((conv, i) => (
                  <span
                    key={i}
                    className="inline-flex items-center gap-1 text-xs bg-emerald-900/30 text-emerald-300 px-2.5 py-1 rounded-lg"
                  >
                    <CheckCircle2 className="w-3 h-3" />
                    {conv}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="space-y-4">
            <h3 className="text-lg font-semibold">Generated Files</h3>
            {result.generated_files?.map((file, i) => (
              <CodePreview
                key={i}
                filePath={file.file_path}
                content={file.content}
                explanation={file.explanation}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default GeneratePage;
