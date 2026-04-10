import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileArchive, File } from "lucide-react";

function FileUploader({ files, onFilesChange }) {
  const onDrop = useCallback(
    (acceptedFiles) => {
      onFilesChange([...files, ...acceptedFiles]);
    },
    [files, onFilesChange]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: true,
  });

  const removeFile = (index) => {
    onFilesChange(files.filter((_, i) => i !== index));
  };

  return (
    <div className="space-y-4">
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all ${
          isDragActive
            ? "border-indigo-400 bg-indigo-400/10"
            : "border-gray-700 hover:border-gray-500 bg-gray-900/50"
        }`}
      >
        <input {...getInputProps()} />
        <Upload className="w-10 h-10 mx-auto mb-3 text-gray-500" />
        {isDragActive ? (
          <p className="text-indigo-300 font-medium">Drop files here...</p>
        ) : (
          <div>
            <p className="text-gray-300 font-medium">
              Drag & drop files or a ZIP archive
            </p>
            <p className="text-gray-500 text-sm mt-1">
              Upload your automation framework code and documentation
            </p>
          </div>
        )}
      </div>

      {files.length > 0 && (
        <div className="space-y-2">
          <p className="text-sm text-gray-400 font-medium">
            {files.length} file{files.length !== 1 ? "s" : ""} selected
          </p>
          <div className="max-h-48 overflow-y-auto space-y-1">
            {files.map((file, index) => (
              <div
                key={`${file.name}-${index}`}
                className="flex items-center justify-between bg-gray-800/50 rounded-lg px-3 py-2 text-sm"
              >
                <div className="flex items-center gap-2 min-w-0">
                  {file.name.endsWith(".zip") ? (
                    <FileArchive className="w-4 h-4 text-yellow-400 shrink-0" />
                  ) : (
                    <File className="w-4 h-4 text-blue-400 shrink-0" />
                  )}
                  <span className="truncate text-gray-300">{file.name}</span>
                  <span className="text-gray-600 shrink-0">
                    ({(file.size / 1024).toFixed(1)} KB)
                  </span>
                </div>
                <button
                  onClick={() => removeFile(index)}
                  className="text-gray-500 hover:text-red-400 ml-2 shrink-0"
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default FileUploader;
