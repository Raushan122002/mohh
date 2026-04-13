import { useState } from 'react';
import { uploadAPI, processAPI } from './api/client';
import { useToast } from './components';
import AIResults from './AIResults';
import './App.css';

interface FileUploadProps {
  onUploadComplete?: (result: any) => void;
}

function FileUpload({ onUploadComplete }: FileUploadProps) {
  const { showSuccess, showError, showLoading, hideToast } = useToast();
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [phase, setPhase] = useState<'idle' | 'uploading' | 'analyzing' | 'complete'>('idle');
  const [result, setResult] = useState<any>(null);
  const [aiResult, setAiResult] = useState<any>(null);
  const [error, setError] = useState('');

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    setError('');

    const files = e.dataTransfer.files;
    if (files && files[0]) {
      await handleFileUpload(files[0]);
    }
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (files && files[0]) {
      await handleFileUpload(files[0]);
    }
  };

  const handleFileUpload = async (file: File) => {
    const allowedTypes = ['application/pdf', 'image/png', 'image/jpeg', 'image/jpg', 'image/tiff', 'image/bmp', 'application/pdf'];
    const allowedExtensions = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp'];
    
    const fileExtension = '.' + file.name.split('.').pop()?.toLowerCase();
    
    if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExtension)) {
      setError('Invalid file type. Allowed: PDF, PNG, JPG, JPEG, TIFF, BMP');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError('File too large. Maximum size: 10MB');
      return;
    }

    setUploading(true);
    setAnalyzing(true);
    setProgress(0);
    setPhase('uploading');
    setError('');

    try {
      setProgress(20);
      const uploadResponse = await uploadAPI.uploadFile(file);
      setResult(uploadResponse);
      
      setPhase('analyzing');
      setProgress(40);

      if (onUploadComplete) {
        onUploadComplete(uploadResponse);
      }

      const fileExt = file.name.split('.').pop()?.toLowerCase() || '';
      const allowedExts = ['png', 'jpg', 'jpeg', 'tiff', 'bmp', 'pdf'];
      
      if (allowedExts.includes(fileExt)) {
        setProgress(60);
        const aiResponse = await processAPI.analyzeFile(file);
        setAiResult(aiResponse);
      } else {
        setError(`AI analysis is not supported for .${fileExt} files. Supported: PNG, JPG, JPEG, TIFF, BMP, PDF`);
      }

      setProgress(100);
      setPhase('complete');
    } catch (err: any) {
      setError(err.message || 'Upload failed. Please try again.');
      setPhase('idle');
    }

    setUploading(false);
    setAnalyzing(false);
  };

  const handleReset = () => {
    setResult(null);
    setAiResult(null);
    setError('');
    setProgress(0);
    setPhase('idle');
  };

  const handleExportExcel = async () => {
    if (aiResult) {
      await processAPI.exportExcel(
        aiResult.status,
        aiResult.bom,
        aiResult.errors,
        aiResult.message
      );
    }
  };

  const getProgressWidth = () => {
    if (phase === 'uploading') return '40%';
    if (phase === 'analyzing') return '80%';
    if (phase === 'complete') return '100%';
    return `${progress}%`;
  };

  return (
    <div className="file-upload-container">
      {phase === 'idle' || phase === 'uploading' || phase === 'analyzing' ? (
        <div
          className={`file-drop-zone ${dragActive ? 'active' : ''} ${uploading ? 'uploading' : ''}`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
        >
          <input
            type="file"
            id="file-upload"
            className="file-input"
            accept=".pdf,.png,.jpg,.jpeg,.tiff,.bmp,.PDF"
            onChange={handleFileChange}
            disabled={uploading}
          />
          
          <label htmlFor="file-upload" className="file-label">
            <div className="upload-icon">
              {phase === 'uploading' || phase === 'analyzing' ? (
                <div className="processing-spinner">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <circle cx="12" cy="12" r="10" strokeOpacity="0.25"/>
                    <path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round"/>
                  </svg>
                </div>
              ) : (
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                  <polyline points="17 8 12 3 7 8"/>
                  <line x1="12" y1="3" x2="12" y2="15"/>
                </svg>
              )}
            </div>
            
            {uploading ? (
              <div className="upload-progress">
                <div className="progress-bar">
                  <div className="progress-fill" style={{ width: getProgressWidth() }}></div>
                </div>
                <p>
                  {phase === 'uploading' && 'Uploading file...'}
                  {phase === 'analyzing' && '🤖 Analyzing with AI...'}
                </p>
                <span className="progress-percentage">{progress}%</span>
              </div>
            ) : (
              <>
                <p className="upload-text">Drag and drop your file here</p>
                <p className="upload-subtext">or click to browse</p>
                <p className="upload-hint">Supported: PDF, PNG, JPG, JPEG, TIFF, BMP (max 10MB)</p>
                <p className="upload-hint-info">AI will analyze images to detect errors and generate BOM</p>
              </>
            )}
          </label>
        </div>
      ) : (
        <div className="upload-result">
          <div className="result-header">
            <div className="result-icon success">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polyline points="20 6 9 17 4 12"/>
              </svg>
            </div>
            <div className="result-info">
              <h4>Upload Complete</h4>
              <p>{result?.original_filename || 'File uploaded'}</p>
            </div>
            <button className="btn-reset" onClick={handleReset}>×</button>
          </div>
          
          <div className="result-details">
            <div className="detail-row">
              <span className="detail-label">File Type</span>
              <span className="detail-value">{result?.file_type}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">File Size</span>
              <span className="detail-value">{result ? (result.file_size / 1024).toFixed(2) : 0} KB</span>
            </div>
          </div>

          {aiResult && (
            <AIResults
              status={aiResult.status}
              bom={aiResult.bom}
              errors={aiResult.errors}
              message={aiResult.message}
              onExportExcel={handleExportExcel}
            />
          )}
        </div>
      )}

      {error && (
        <div className="upload-error">
          <span className="error-icon">!</span>
          {error}
        </div>
      )}
    </div>
  );
}

export default FileUpload;