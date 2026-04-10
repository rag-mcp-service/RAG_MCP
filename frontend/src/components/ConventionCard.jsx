import { Tag } from "lucide-react";

function ConventionCard({ convention }) {
  return (
    <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-5 hover:border-gray-600 transition-colors">
      <div className="flex items-start gap-3">
        <Tag className="w-5 h-5 text-indigo-400 mt-0.5 shrink-0" />
        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono px-2 py-0.5 bg-indigo-900/50 text-indigo-300 rounded">
              {convention.category}
            </span>
          </div>
          <p className="font-medium text-gray-200 mb-1">{convention.pattern}</p>
          <p className="text-sm text-gray-400 mb-3">{convention.description}</p>
          {convention.examples?.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {convention.examples.map((ex, i) => (
                <code
                  key={i}
                  className="text-xs bg-gray-900 text-emerald-400 px-2 py-1 rounded font-mono"
                >
                  {ex}
                </code>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ConventionCard;
