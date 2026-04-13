import { useState, useCallback, useRef, useEffect } from 'react';
import { uploadAPI, processAPI, drawingAPI } from './api/client';
import './Dashboard.css';

/**
 * FRONTEND FLOW - React Component
 * ================================
 * 
 * Overall Flow: User Upload → Backend Store → OCR → AI Processing → Decision → UI Update
 * 
 * A. Upload Flow:
 * 1. User selects file (PDF/Image)
 * 2. Call POST /upload
 * 3. Receive drawing_id (file_id) in response
 * 4. Store drawing_id in state
 * 
 * B. Process Flow:
 * 1. User clicks "Analyze Drawing"
 * 2. Call POST /process with { drawing_id }
 * 3. Show loader while processing
 * 4. Receive response with status (error/success)
 * 
 * C. Response Handling:
 * - IF response.status == "error":
 *   - Show error list in UI
 *   - Show message: "Fix drawing before generating BOM"
 *   - Disable "Generate BOM" button
 * - IF response.status == "success":
 *   - Show BOM table
 *   - Enable "Download Excel"
 * 
 * D. Dashboard Data (Real-time):
 * - On page load, call:
 *   GET /dashboard-summary
 *   GET /recent-drawings
 *   GET /error-stats
 *   GET /bom-stats
 * - Update UI dynamically
 */

interface ProcessedDrawing {
  id: number;
  file_name: string;
  created_at: string;
  status: string;
  errors_found: number;
  bom_count: number;
}

interface DashboardStats {
  total_drawings: number;
  total_boms: number;
  errors_detected: number;
  recent_drawings: ProcessedDrawing[];
  error_breakdown: { name: string; count: number; color: string }[];
  bom_highlights: { name: string; count: number }[];
}

interface DashboardProps {
  onLogout: () => void;
  userName: string;
}

const Dashboard: React.FC<DashboardProps> = ({ onLogout, userName }) => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [processingMode, setProcessingMode] = useState<'idle' | 'error' | 'bom'>('idle');
  const [result, setResult] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [processedDrawings, setProcessedDrawings] = useState<ProcessedDrawing[]>([]);
  const [stats, setStats] = useState<DashboardStats>({
    total_drawings: 0,
    total_boms: 0,
    errors_detected: 0,
    recent_drawings: [],
    error_breakdown: [],
    bom_highlights: []
  });
  const [loadingStats, setLoadingStats] = useState(true);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  // Store drawing_id from upload response for process API
  const [drawingId, setDrawingId] = useState<number | null>(null);

  const loadDashboardData = useCallback(async () => {
    setLoadingStats(true);
    try {
      const response = await drawingAPI.getSummary();
      setStats(response);
      setProcessedDrawings(response.recent_drawings || []);
    } catch (err) {
      console.error('Error loading dashboard data:', err);
    } finally {
      setLoadingStats(false);
    }
  }, []);

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (validateFile(droppedFile)) {
        setFile(droppedFile);
        setErrorMsg('');
        setSuccessMsg('');
      }
    }
  };

  const validateFile = (f: File): boolean => {
    const allowedTypes = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp'];
    const ext = '.' + f.name.split('.').pop()?.toLowerCase();
    if (!allowedTypes.includes(ext)) {
      setErrorMsg('Invalid file type. Please upload PDF or image file.');
      return false;
    }
    return true;
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (validateFile(selectedFile)) {
        setFile(selectedFile);
        setErrorMsg('');
        setSuccessMsg('');
      }
    }
  };

  const handleUpload = async () => {
    /**
     * UPLOAD FLOW
     * 1. Create FormData with file
     * 2. Call POST /upload
     * 3. Receive response with drawing_id (file_id)
     * 4. Store drawing_id in state for process API
     */
    if (!file) {
      setErrorMsg('Please select a file first.');
      return;
    }
    setUploading(true);
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const formData = new FormData();
      formData.append('file', file);
      // Upload file and get drawing_id (file_id) from response
      const response = await uploadAPI.upload(formData);
      // Store drawing_id for process API
      setDrawingId(response.drawing_id);
      setSuccessMsg(`File uploaded successfully! (ID: ${response.drawing_id})`);
      await loadDashboardData();
    } catch (err: any) {
      setErrorMsg(err.message || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  /**
   * ANALYZE DRAWING - Complete Flow
   * ================================
   * 1. Upload file (PDF/Image) → Get drawing_id
   * 2. Call /process with drawing_id
   * 3. Backend: PDF → OCR.space → Extract Text
   * 4. Backend: Clean Text
   * 5. Backend: Send to OpenRouter AI
   * 6. AI: Understand Drawing + Legend
   * 7. AI: Either detect errors OR generate BOM
   * 8. Return: status="error" or status="success"
   * 9. Frontend: Show errors OR show BOM table
   */
  const handleAnalyzeDrawing = async () => {
    if (!file) {
      setErrorMsg('Please select a file first.');
      return;
    }
    
    setAnalyzing(true);
    setProcessingMode('analyze');
    setErrorMsg('');
    setSuccessMsg('');
    setResult(null);
    
    try {
      // Step 1: Upload file → Get drawing_id
      const formData = new FormData();
      formData.append('file', file);
      const uploadResponse = await uploadAPI.upload(formData);
      const newDrawingId = uploadResponse.drawing_id;
      setDrawingId(newDrawingId);
      
      setSuccessMsg('File uploaded. Processing: PDF → OCR → AI → BOM...');
      
      // Step 2: Process with AI (PDF → OCR → Clean → AI → BOM/Errors)
      const data = await processAPI.analyzeById(newDrawingId);
      setResult(data);
      
      // Step 3: Handle Response
      if (data.status === 'error') {
        setErrorMsg(`Found ${data.errors?.total_errors || 0} errors. Fix drawing before BOM.`);
        setSuccessMsg('');
      } else {
        const bomCount = data.bom?.total_items || 0;
        setSuccessMsg(`Success! Generated BOM with ${bomCount} items.`);
      }
      
      // Step 4: Refresh dashboard
      await loadDashboardData();
      
    } catch (err: any) {
      setErrorMsg(err.message || 'Analysis failed. Please try again.');
    } finally {
      setAnalyzing(false);
      setProcessingMode('idle');
    }
  };

  const handleErrorCheck = async () => {
    /**
     * PROCESS FLOW (Error Check)
     * 1. Check if drawing_id exists (from upload)
     * 2. Call POST /process with { drawing_id }
     * 3. Show loader while processing
     * 4. Handle response:
     *    - IF status == "error": Show error list, message "Fix drawing before BOM"
     *    - IF status == "success": Show "No errors found"
     * 5. Refresh dashboard data
     */
    if (!drawingId) {
      setErrorMsg('Please upload a file first to get a file ID.');
      return;
    }
    setAnalyzing(true);
    setProcessingMode('error');
    setErrorMsg('');
    setSuccessMsg('');
    setResult(null);
    try {
      // Call process API with drawing_id
      const data = await processAPI.analyzeById(drawingId);
      setResult(data);
      
      // RESPONSE HANDLING
      if (data.status === 'error') {
        // Show error list, disable BOM button
        setErrorMsg(`Found ${data.errors?.total_errors || 0} errors. Please fix before generating BOM.`);
        setSuccessMsg('');
      } else {
        // Valid drawing - no errors
        setSuccessMsg('No errors found! Drawing is valid.');
      }
      await loadDashboardData();
    } catch (err: any) {
      setErrorMsg(err.message || 'Error check failed. Please try again.');
    } finally {
      setAnalyzing(false);
      setProcessingMode('idle');
    }
  };

  const handleGenerateBOM = async () => {
    /**
     * PROCESS FLOW (Generate BOM)
     * Only called when drawing has no errors
     * Calls process API to get BOM data
     */
    if (!drawingId) {
      setErrorMsg('Please upload a file first.');
      return;
    }
    if (result?.errors?.total_errors > 0 || result?.status === 'error') {
      setErrorMsg('Issues found. Please fix errors before generating BOM.');
      return;
    }
    setAnalyzing(true);
    setProcessingMode('bom');
    setErrorMsg('');
    setSuccessMsg('');
    try {
      // Call process API with drawing_id
      const data = await processAPI.analyzeById(drawingId);
      setResult(data);
      setSuccessMsg('BOM generated successfully!');
      await loadDashboardData();
    } catch (err: any) {
      setErrorMsg(err.message || 'BOM generation failed. Please try again.');
    } finally {
      setAnalyzing(false);
      setProcessingMode('idle');
    }
  };

  const handleDownloadBOM = async () => {
    if (!drawingId) {
      setErrorMsg('No drawing available for download.');
      return;
    }
    try {
      await processAPI.downloadById(drawingId);
    } catch (err: any) {
      setErrorMsg(err.message || 'Download failed.');
    }
  };

  // Determine if BOM can be generated
  // Only enable if: has result AND status === "success" AND no errors
  const canGenerateBOM = result && result.status === 'success' && result.errors?.total_errors === 0;
  // Check if there are errors
  const hasErrors = result?.status === 'error' || result?.errors?.total_errors > 0;
  // Check if processing was successful (valid drawing)
  const isSuccess = result && result.status === 'success' && !hasErrors;

  const renderNavbar = () => (
    <nav className="navbar">
      <div className="navbar-left">
        <div className="navbar-logo">
          <svg className="logo-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>
          </svg>
          <span className="logo-text">AI Drawing Validation & BOM Automation</span>
        </div>
      </div>
      <div className="navbar-menu">
        <button className={`nav-link ${activeTab === 'dashboard' ? 'active' : ''}`} onClick={() => setActiveTab('dashboard')}>Dashboard</button>
        <button className={`nav-link ${activeTab === 'history' ? 'active' : ''}`} onClick={() => setActiveTab('history')}>History</button>
        <button className={`nav-link ${activeTab === 'metrics' ? 'active' : ''}`} onClick={() => setActiveTab('metrics')}>Metrics</button>
        <button className={`nav-link ${activeTab === 'settings' ? 'active' : ''}`} onClick={() => setActiveTab('settings')}>Settings</button>
      </div>
      <div className="navbar-right">
        <div className="profile-icon">{userName?.charAt(0).toUpperCase() || 'U'}</div>
        <button onClick={onLogout} className="logout-btn">Logout</button>
      </div>
    </nav>
  );

  const renderDashboard = () => (
    <div className="dashboard-layout">
      {/* LEFT SECTION - Upload */}
      <section className="left-panel">
        <div className="upload-card">
          <h2 className="card-title">Upload Drawing</h2>
          <div
            className={`upload-area ${dragActive ? 'drag-active' : ''} ${file ? 'has-file' : ''}`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.tiff,.bmp"
              onChange={handleFileChange}
              style={{ display: 'none' }}
            />
            <div className="upload-icon">
              {file ? (
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <polyline points="14 2 14 8 20 8"/>
                  <polyline points="9 15 12 18 15 15"/>
                  <line x1="12" y1="12" x2="12" y2="18"/>
                </svg>
              ) : (
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                  <polyline points="17 8 12 3 7 8"/>
                  <line x1="12" y1="3" x2="12" y2="15"/>
                </svg>
              )}
            </div>
            <p className="upload-text">
              {file ? file.name : 'Drag & drop a PDF or image drawing here or click to upload'}
            </p>
            <span className="upload-hint">Supported: PDF, PNG, JPG, TIFF</span>
          </div>
          <div className="upload-buttons">
            <button 
              className="btn-analyze full-width" 
              onClick={handleAnalyzeDrawing} 
              disabled={!file || analyzing}
            >
              {analyzing ? (
                <>
                  <span className="loading-spinner"></span>
                  Processing: PDF → OCR → AI → BOM...
                </>
              ) : (
                'Analyze Drawing'
              )}
            </button>
          </div>
        </div>

        {/* Status Messages */}
        {(errorMsg || successMsg) && (
          <div className={`message ${errorMsg ? 'error-message' : 'success-message'}`}>
            {errorMsg || successMsg}
          </div>
        )}

        {/* Result Card */}
        {result && (
          <div className="result-card">
            <div className="result-header">
              <h3>Analysis Result</h3>
              {hasErrors && <span className="badge error-badge">Error Found</span>}
              {isSuccess && <span className="badge success-badge">Valid Drawing</span>}
            </div>
            {hasErrors && result.errors?.errors && (
              <div className="error-details">
                <h4>Errors Detected:</h4>
                <ul>
                  {result.errors.errors.slice(0, 5).map((err: any, idx: number) => (
                    <li key={idx}>
                      <span className="error-type">{err.type}</span>
                      <span className="error-desc">{err.description}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {isSuccess && result.bom && (
              <div className="bom-result">
                <h4>Generated BOM:</h4>
                <p>{result.bom.total_items || 0} items, {result.bom.total_quantity || 0} total quantity</p>
                <button className="btn-download-report" onClick={() => processAPI.exportReviewReport(result)}>
                  Download Report (Excel)
                </button>
              </div>
            )}
          </div>
        )}
      </section>

      {/* CENTER SECTION - Table */}
      <section className="center-panel">
        {/* Recent Drawings Table */}
        <div className="table-card">
          <div className="table-header">
            <h2 className="card-title">Recent Processed Drawings</h2>
          </div>
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>File Name</th>
                  <th>Date Processed</th>
                  <th>Errors Found</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {loadingStats ? (
                  <tr>
                    <td colSpan={4} className="empty-cell">
                      <span className="loading-spinner"></span> Loading...
                    </td>
                  </tr>
                ) : processedDrawings.length > 0 ? (
                  processedDrawings.slice(0, 5).map((drawing) => (
                    <tr key={drawing.id}>
                      <td className="file-name">{drawing.file_name}</td>
                      <td>{drawing.created_at ? new Date(drawing.created_at).toLocaleDateString() : '-'}</td>
                      <td>
                        <span className={`status-dot ${drawing.errors_found > 0 ? 'error' : 'success'}`}>
                          {drawing.errors_found}
                        </span>
                      </td>
                      <td>
                        <button className="btn-view">View Results</button>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={4} className="empty-cell">No recent drawings</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* RIGHT SECTION - Summary + Analytics */}
      <section className="right-panel">
        {/* Summary Cards */}
        <div className="summary-cards">
          <div className="summary-card">
            <div className="summary-icon primary">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
              </svg>
            </div>
            <div className="summary-info">
              <span className="summary-value">{loadingStats ? '-' : stats.total_drawings}</span>
              <span className="summary-label">Total Drawings</span>
            </div>
          </div>

          <div className="summary-card">
            <div className="summary-icon danger">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="8" x2="12" y2="12"/>
                <line x1="12" y1="16" x2="12.01" y2="16"/>
              </svg>
            </div>
            <div className="summary-info">
              <span className="summary-value">{loadingStats ? '-' : stats.errors_detected}</span>
              <span className="summary-label">Errors Detected</span>
            </div>
          </div>

          <div className="summary-card">
            <div className="summary-icon success">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
                <polyline points="9 15 12 18 15 15"/>
              </svg>
            </div>
            <div className="summary-info">
              <span className="summary-value">{loadingStats ? '-' : stats.total_boms}</span>
              <span className="summary-label">BOMs Generated</span>
            </div>
          </div>
        </div>

        {/* Error Breakdown */}
        <div className="breakdown-card">
          <h2 className="card-title">Error Breakdown</h2>
          <ul className="breakdown-list">
            {loadingStats ? (
              <li className="breakdown-item"><span className="loading-spinner"></span> Loading...</li>
            ) : stats.error_breakdown && stats.error_breakdown.length > 0 ? (
              stats.error_breakdown.map((item, index) => (
                <li key={index} className="breakdown-item">
                  <span className="breakdown-dot" style={{ background: item.color }}></span>
                  <span className="breakdown-name">{item.name}</span>
                  <span className="breakdown-count">{item.count}</span>
                </li>
              ))
            ) : (
              <li className="breakdown-item">
                <span className="breakdown-name">No errors recorded</span>
              </li>
            )}
          </ul>
        </div>

        {/* BOM Highlights */}
        <div className="bom-card">
          <h2 className="card-title">BOM Highlights</h2>
          <ul className="bom-list">
            {loadingStats ? (
              <li className="bom-item"><span className="loading-spinner"></span> Loading...</li>
            ) : stats.bom_highlights && stats.bom_highlights.length > 0 ? (
              stats.bom_highlights.map((item, index) => (
                <li key={index} className="bom-item">
                  <span className="bom-name">{item.name}</span>
                  <span className="bom-count">{item.count}</span>
                </li>
              ))
            ) : (
              <li className="bom-item">
                <span className="bom-name">No BOM items</span>
              </li>
            )}
          </ul>
          <button className="btn-download" onClick={handleDownloadBOM} disabled={!result?.bom}>
            Download All BOMs
          </button>
        </div>
      </section>
    </div>
  );

  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard':
        return renderDashboard();
      case 'history':
        return (
          <div className="page-content">
            <h1 className="page-title">History</h1>
            <div className="table-card full-width">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>File Name</th>
                    <th>Date Processed</th>
                    <th>Status</th>
                    <th>Errors Found</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {processedDrawings.length > 0 ? (
                    processedDrawings.map((drawing) => (
                      <tr key={drawing.id}>
                        <td className="file-name">{drawing.file_name}</td>
                        <td>{drawing.created_at ? new Date(drawing.created_at).toLocaleDateString() : '-'}</td>
                        <td><span className={`status-badge ${drawing.status}`}>{drawing.status || 'Pending'}</span></td>
                        <td><span className={`status-dot ${drawing.errors_found > 0 ? 'error' : 'success'}`}>{drawing.errors_found}</span></td>
                        <td><button className="btn-view">View Results</button></td>
                      </tr>
                    ))
                  ) : (
                    <tr><td colSpan={5} className="empty-cell">No history available</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        );
      case 'metrics':
        return (
          <div className="page-content">
            <h1 className="page-title">Metrics</h1>
            <p className="empty-text">Metrics coming soon...</p>
          </div>
        );
      case 'settings':
        return (
          <div className="page-content">
            <h1 className="page-title">Settings</h1>
            <div className="settings-card">
              <h2 className="card-title">Account Settings</h2>
              <div className="setting-item">
                <label>Name</label>
                <input type="text" value={userName || ''} readOnly />
              </div>
              <div className="setting-item">
                <label>Role</label>
                <input type="text" value="Admin" readOnly />
              </div>
            </div>
          </div>
        );
      default:
        return renderDashboard();
    }
  };

  return (
    <div className="app-container">
      {renderNavbar()}
      {renderContent()}
    </div>
  );
};

export default Dashboard;