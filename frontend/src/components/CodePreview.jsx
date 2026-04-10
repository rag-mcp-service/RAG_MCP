import { useState } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import { Copy, Check, FileCode } from "lucide-react";

function CodePreview({ filePath, content, explanation, language }) {
  const [copied, setCopied] = useState(false);

  const detectedLang =
    language ||
    (filePath?.endsWith(".py")
      ? "python"
      : filePath?.endsWith(".js") || filePath?.endsWith(".jsx")
      ? "javascript"
      : filePath?.endsWith(".ts") || filePath?.endsWith(".tsx")
      ? "typescript"
      : filePath?.endsWith(".java")
      ? "java"
      : filePath?.endsWith(".cs")
      ? "csharp"
      : filePath?.endsWith(".rb")
      ? "ruby"
      : "text");

  const handleCopy = async () => {
    await navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="border border-gray-700 rounded-xl overflow-hidden">
      <div className="flex items-center justify-between bg-gray-800 px-4 py-2 border-b border-gray-700">
        <div className="flex items-center gap-2">
          <FileCode className="w-4 h-4 text-indigo-400" />
          <span className="text-sm font-mono text-gray-300">{filePath}</span>
        </div>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1 text-xs text-gray-400 hover:text-gray-200 transition-colors"
        >
          {copied ? (
            <>
              <Check className="w-3 h-3" /> Copied
            </>
          ) : (
            <>
              <Copy className="w-3 h-3" /> Copy
            </>
          )}
        </button>
      </div>
      {explanation && (
        <div className="bg-gray-800/50 px-4 py-2 border-b border-gray-700 text-sm text-gray-400">
          {explanation}
        </div>
      )}
      <SyntaxHighlighter
        language={detectedLang}
        style={oneDark}
        customStyle={{
          margin: 0,
          borderRadius: 0,
          fontSize: "0.85rem",
          background: "#0d1117",
        }}
        showLineNumbers
      >
        {content}
      </SyntaxHighlighter>
    </div>
  );
}

export default CodePreview;
