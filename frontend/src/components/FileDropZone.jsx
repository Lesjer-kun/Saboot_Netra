import { useRef, useState } from "react";
import { Upload } from "lucide-react";

/**
 * Drag-and-drop + click-to-browse file picker built on the HTML5 File API.
 * Calls onFile(File) exactly once per selection.
 */
export default function FileDropZone({ onFile, accept, label = "Drop evidence file here or click to browse", hint }) {
  const inputRef = useRef(null);
  const [over, setOver] = useState(false);

  function handleFiles(files) {
    if (files && files[0]) onFile(files[0]);
  }

  return (
    <div
      className={`dropzone ${over ? "over" : ""}`}
      onClick={() => inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); handleFiles(e.dataTransfer.files); }}
    >
      <Upload size={26} />
      <div style={{ marginTop: 8 }}>{label}</div>
      {hint && <div className="small muted" style={{ marginTop: 4 }}>{hint}</div>}
      <input ref={inputRef} type="file" accept={accept} onChange={(e) => { handleFiles(e.target.files); e.target.value = ""; }} />
    </div>
  );
}
