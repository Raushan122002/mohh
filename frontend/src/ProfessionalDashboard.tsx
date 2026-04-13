import { useState, useEffect, useCallback, useRef } from 'react';
import { uploadAPI, processAPI, drawingAPI } from './api/client';
import './App.css';
import './Dashboard.css';

interface ProcessedDrawing {
  id: number;
  file_name: string;
  created_at: string;
  status: string;
  errors_found: number;
}

interface ProfessionalDashboardProps {
  onLogout: () => void;
  userName: string;
  userRole?: string;
  onGoToAdmin?: () => void;
}

const ProfessionalDashboard: React.FC<ProfessionalDashboardProps> = ({ onLogout, userName, userRole, onGoToAdmin }) => {
  const [activeTab, setActiveTab] = useState<'dashboard' | 'history' | 'metrics'>('dashboard');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [processingMode, setProcessingMode] = useState<'idle' | 'error' | 'bom'>('idle');
  const [result, setResult] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [processedDrawings, setProcessedDrawings] = useState<ProcessedDrawing[]>([]);
  const [stats, setStats] = useState({ total: 0, errors: 0, boms: 0, pending: 0, validated: 0, rejected: 0, inProgress: 0, processing: 0 });
  const [errorBreakdown, setErrorBreakdown] = useState<{name: string; count: number; color: string}[]>([]);
  const [bomHighlights, setBomHighlights] = useState<{name: string; count: number}[]>([]);
  const [loading, setLoading] = useState(true);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [drawingId, setDrawingId] = useState<number | null>(null);
  const [selectedDrawing, setSelectedDrawing] = useState<any>(null);
  const [showDetailsModal, setShowDetailsModal] = useState(false);

  const loadDashboardData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await drawingAPI.getSummary();
      setStats({
        total: data.total_drawings || 0,
        errors: data.errors_detected || 0,
        boms: data.total_boms || 0,
        pending: data.pending || 0,
        validated: data.validated || 0,
        rejected: data.rejected || 0,
        inProgress: 0,
        processing: 0
      });
      setErrorBreakdown(data.error_breakdown || []);
      setBomHighlights(data.bom_highlights || []);
    } catch (err) {
      console.error('Error loading dashboard data:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadProcessedDrawings = useCallback(async () => {
    try {
      const response = await drawingAPI.getAll();
      const drawings = Array.isArray(response.data) ? response.data : response;
      const processed = drawings.map((d: any) => ({
        id: d.id,
        file_name: d.file_name || d.fileName,
        created_at: d.created_at || d.createdAt || new Date().toISOString(),
        status: d.status || 'pending',
        errors_found: d.boms?.length || 0,
      }));
      setProcessedDrawings(processed);
    } catch (err) {
      console.error('Error loading drawings:', err);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'dashboard') {
      loadDashboardData();
      loadProcessedDrawings();
    }
  }, [activeTab, loadDashboardData, loadProcessedDrawings]);

  const handleViewDetails = async (drawing: ProcessedDrawing) => {
    try {
      const data = await drawingAPI.getById(drawing.id);
      setSelectedDrawing(data);
      setShowDetailsModal(true);
    } catch (err) {
      console.error('Error loading drawing details:', err);
      setErrorMsg('Failed to load drawing details');
    }
  };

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
      
      // Step 2: Process with AI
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
      await loadProcessedDrawings();
      await loadDashboardData();
      
    } catch (err: any) {
      setErrorMsg(err.message || 'Analysis failed. Please try again.');
    } finally {
      setAnalyzing(false);
      setProcessingMode('idle');
    }
  };

  const handleUpload = async () => {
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
      await uploadAPI.upload(formData);
      setSuccessMsg('File uploaded successfully!');
      await loadProcessedDrawings();
    } catch (err: any) {
      setErrorMsg(err.message || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const canGenerateBOM = result && result.bom?.items?.length > 0;
  const hasErrors = result?.errors?.total_errors > 0;

  const handleErrorCheck = async () => {
    if (!file) {
      setErrorMsg('Please select a file first.');
      return;
    }
    setAnalyzing(true);
    setProcessingMode('error');
    setErrorMsg('');
    setSuccessMsg('');
    setResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('mode', 'error');
      const response = await processAPI.analyze(formData);
      const data = response.data || response;
      setResult(data);
      if (data.errors?.total_errors > 0) {
        setErrorMsg(`Found ${data.errors.total_errors} errors. Please fix before generating BOM.`);
        setSuccessMsg('');
      } else {
        setSuccessMsg('No errors found! Drawing is valid.');
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Error check failed. Please try again.');
    } finally {
      setAnalyzing(false);
      setProcessingMode('idle');
    }
  };

  const handleGenerateBOM = async () => {
    if (!file) {
      setErrorMsg('Please select a file first.');
      return;
    }
    if (!canGenerateBOM) {
      setErrorMsg('Please analyze the drawing first to generate BOM.');
      return;
    }
    setSuccessMsg('BOM ready for download!');
  };

  const handleDownloadBOM = async () => {
    if (!drawingId) {
      setErrorMsg('Please analyze a drawing first to download BOM.');
      return;
    }
    try {
      await processAPI.downloadById(drawingId);
    } catch (err: any) {
      setErrorMsg(err.message || 'Download failed.');
    }
  };

  return (
    <div className="min-h-screen" style={{ background: '#F9FAFB' }}>
      {/* Navbar */}
      <nav className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.804 2.885 2.165a1.724 1.724 0 00-1.272 1.518c0 1.354.62 2.559 1.518 2.773 1.072.214 2.16.93 2.612 1.776.536.828.738 1.814.538 2.772-.282 1.356-1.348 2.246-2.772.538-.946-.252-1.562-1.54-1.776-2.612a1.724 1.724 0 00-1.518-1.272c-.914.265-2.165-.341-2.165-.885a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 002.573-1.066c.94 1.543-.804 3.31-2.165 2.885a1.724 1.724 0 001.518 1.272c1.354 0 2.559-.62 2.773-1.518.214-1.072.93-2.16 1.776-2.612.828-.536 1.814-.738 2.772-.538 1.356.282 2.246 1.348 2.772 2.772.252.946 1.54 1.562 2.612 1.776a1.724 1.724 0 001.518 1.518c.914-.265.341 2.165.885 2.165a1.724 1.724 0 002.573 1.066c1.756-.426 2.924 1.756 3.35 3.35a1.724 1.724 0 001.066 2.573c.94-1.543-.804-3.31-2.165-2.885a1.724 1.724 0 00-1.518-1.272c-1.354 0-2.559.62-2.773 1.518a1.724 1.724 0 00-1.776 2.612c-.536.828-.738 1.814-.538 2.772.282 1.356 1.348 2.246 2.772.538.946-.252 1.562-1.54 1.776-2.612a1.724 1.724 0 001.518-1.272c.914.265 2.165-.341 2.165-.885a1.724 1.724 0 001.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 00-2.573-1.066c-.94 1.543.804 3.31 2.165 2.885.899-.299 1.533-.989 1.772-1.776z" />
              <circle cx="12" cy="12" r="3" />
            </svg>
          </div>
          <span className="text-lg font-bold text-gray-900">AI Drawing Validation & BOM Automation</span>
        </div>

        <div className="flex items-center gap-6">
          <div className="flex gap-4">
            <button 
              onClick={() => setActiveTab('dashboard')}
              className={`text-sm font-medium pb-1 transition-colors ${activeTab === 'dashboard' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-900'}`}
            >
              Dashboard
            </button>
            <button 
              onClick={() => setActiveTab('history')}
              className={`text-sm font-medium pb-1 transition-colors ${activeTab === 'history' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-900'}`}
            >
              History
            </button>
            <button 
              onClick={() => setActiveTab('metrics')}
              className={`text-sm font-medium pb-1 transition-colors ${activeTab === 'metrics' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-900'}`}
            >
              Metrics
            </button>
            {userRole === 'admin' && (
              <button onClick={onGoToAdmin} className="text-sm font-medium text-gray-500 hover:text-blue-600 transition-colors">
                Admin Panel
              </button>
            )}
          </div>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center text-white font-semibold text-sm">
              {userName?.charAt(0).toUpperCase() || 'U'}
            </div>
            <button onClick={onLogout} className="text-sm text-gray-500 hover:text-red-600 transition-colors font-medium">
              Logout
            </button>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="p-6">
        {activeTab === 'dashboard' && (
          <div className="grid grid-cols-12 gap-6">
            {/* LEFT COLUMN - Upload Drawing */}
            <div className="col-span-12 lg:col-span-4">
            <div className="bg-white rounded-xl shadow-md border border-gray-100 p-5">
              <h2 className="text-base font-semibold text-gray-900 mb-4">Upload Drawing</h2>
              
              <div
                onClick={() => fileInputRef.current?.click()}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all ${
                  dragActive 
                    ? 'border-blue-500 bg-blue-50' 
                    : 'border-gray-300 hover:border-blue-400 hover:bg-gray-50'
                }`}
              >
                <input 
                  ref={fileInputRef}
                  type="file" 
                  accept=".pdf,.png,.jpg,.jpeg,.tiff,.bmp"
                  onChange={handleFileChange}
                  className="hidden"
                />
                <div className="w-12 h-12 mx-auto mb-3 bg-blue-100 rounded-xl flex items-center justify-center">
                  <svg className="w-6 h-6 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                  </svg>
                </div>
                <p className="text-gray-600 text-sm mb-1">
                  Drag & drop a PDF or image drawing here or click to upload
                </p>
                <p className="text-gray-400 text-xs">
                  Supported: PDF, PNG, JPG, JPEG, TIFF, BMP
                </p>
              </div>

              {file && (
                <div className="mt-4 p-3 bg-blue-50 rounded-lg">
                  <p className="text-sm text-blue-700 font-medium">Selected: {file.name}</p>
                </div>
              )}

              {errorMsg && (
                <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
                  <p className="text-sm text-red-600">{errorMsg}</p>
                </div>
              )}

              {successMsg && (
                <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
                  <p className="text-sm text-green-600">{successMsg}</p>
                </div>
              )}

              <div className="mt-4">
                <button 
                  onClick={handleAnalyzeDrawing}
                  disabled={!file || analyzing}
                  className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-xl font-medium transition-colors"
                >
                  {analyzing ? 'Processing: PDF → OCR → AI → BOM...' : 'Analyze Drawing'}
                </button>
              </div>
            </div>
          </div>

          {/* CENTER COLUMN - Actions + Table */}
          <div className="col-span-12 lg:col-span-5">
            {/* Action Cards */}
            <div className="grid grid-cols-2 gap-4 mb-6">
              {/* Detect Errors Card */}
              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-5">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 rounded-xl bg-orange-100 flex items-center justify-center">
                    <svg className="w-5 h-5 text-orange-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                  </div>
                  <h3 className="font-semibold text-gray-900">Detect Errors</h3>
                </div>
                <p className="text-sm text-gray-500 mb-4">Analyze drawing for errors and issues</p>
                <button 
                  onClick={handleErrorCheck}
                  disabled={!file || analyzing}
                  className="w-full py-2.5 px-4 bg-orange-500 hover:bg-orange-600 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-xl font-medium transition-colors"
                >
                  {analyzing && processingMode === 'error' ? 'Checking...' : 'Run Error Check'}
                </button>
              </div>

              {/* Generate BOM Card */}
              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-5">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 rounded-xl bg-green-100 flex items-center justify-center">
                    <svg className="w-5 h-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                    </svg>
                  </div>
                  <h3 className="font-semibold text-gray-900">Generate BOM</h3>
                </div>
                <p className="text-sm text-gray-500 mb-4">Generate Bill of Materials from drawing</p>
                <button 
                  onClick={handleGenerateBOM}
                  disabled={!file || !canGenerateBOM}
                  className="w-full py-2.5 px-4 bg-green-500 hover:bg-green-600 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-xl font-medium transition-colors"
                >
                  {analyzing && processingMode === 'bom' ? 'Generating...' : 'Generate BOM'}
                </button>
              </div>
            </div>

            {/* Status Badge */}
            {result && (
              <div className="mb-6">
                {hasErrors ? (
                  <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-xl">
                    <span className="w-3 h-3 bg-red-500 rounded-full"></span>
                    <span className="text-sm font-medium text-red-700">Error Found - {result.errors.total_errors} issues detected</span>
                  </div>
                ) : canGenerateBOM ? (
                  <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-xl">
                    <span className="w-3 h-3 bg-green-500 rounded-full"></span>
                    <span className="text-sm font-medium text-green-700">Valid Drawing - Ready to generate BOM</span>
                  </div>
                ) : null}
              </div>
            )}

            {/* Errors Display */}
            {result && hasErrors && result.errors?.errors && (
              <div className="bg-white rounded-xl shadow-md border border-gray-100 overflow-hidden mb-6">
                <div className="px-5 py-4 border-b border-gray-100 bg-red-50">
                  <h2 className="text-base font-semibold text-red-800">Errors Found</h2>
                </div>
                <div className="max-h-64 overflow-y-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-5 py-2 text-left text-xs font-medium text-gray-500">Type</th>
                        <th className="px-5 py-2 text-left text-xs font-medium text-gray-500">Description</th>
                        <th className="px-5 py-2 text-left text-xs font-medium text-gray-500">Severity</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {result.errors.errors.map((err: any, idx: number) => (
                        <tr key={idx} className="hover:bg-gray-50">
                          <td className="px-5 py-3 text-sm font-medium text-red-600">{err.type}</td>
                          <td className="px-5 py-3 text-sm text-gray-600">{err.description}</td>
                          <td className="px-5 py-3 text-sm">
                            <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                              err.severity === 'High' ? 'bg-red-100 text-red-700' :
                              err.severity === 'Medium' ? 'bg-orange-100 text-orange-700' :
                              'bg-yellow-100 text-yellow-700'
                            }`}>
                              {err.severity}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* BOM Table Display */}
            {result && canGenerateBOM && result.bom?.items && (
              <div className="bg-white rounded-xl shadow-md border border-gray-100 overflow-hidden mb-6">
                <div className="px-5 py-4 border-b border-gray-100 bg-green-50 flex items-center justify-between">
                  <h2 className="text-base font-semibold text-green-800">Generated BOM</h2>
                  <button
                    onClick={handleDownloadBOM}
                    className="px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white text-sm rounded-lg font-medium transition-colors flex items-center gap-2"
                  >
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                    </svg>
                    Download Excel
                  </button>
                </div>
                <div className="max-h-64 overflow-y-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase">Material</th>
                        <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase">Code</th>
                        <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase">Component</th>
                        <th className="px-5 py-3 text-right text-xs font-medium text-gray-500 uppercase">Qty</th>
                        <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase">Unit</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {result.bom.items.map((item: any, idx: number) => (
                        <tr key={idx} className="hover:bg-gray-50">
                          <td className="px-5 py-3 text-sm font-medium text-gray-900">{item.material}</td>
                          <td className="px-5 py-3 text-sm text-gray-600">{item.code}</td>
                          <td className="px-5 py-3 text-sm text-gray-600">{item.component}</td>
                          <td className="px-5 py-3 text-sm text-gray-900 text-right">{item.quantity}</td>
                          <td className="px-5 py-3 text-sm text-gray-500">{item.unit}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="px-5 py-3 bg-gray-50 border-t border-gray-100">
                  <p className="text-sm font-medium text-gray-700">Total Items: {result.bom.total_items} | Total Quantity: {result.bom.total_quantity || 0}</p>
                </div>
              </div>
            )}

            {/* Recent Drawings Table */}
            <div className="bg-white rounded-xl shadow-md border border-gray-100 overflow-hidden">
              <div className="px-5 py-4 border-b border-gray-100">
                <h2 className="text-base font-semibold text-gray-900">Recent Processed Drawings</h2>
              </div>
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">File Name</th>
                    <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date Processed</th>
                    <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Errors Found</th>
                    <th className="px-5 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {processedDrawings.length > 0 ? (
                    processedDrawings.slice(0, 5).map((drawing) => (
                      <tr key={drawing.id} className="hover:bg-gray-50 transition-colors">
                        <td className="px-5 py-4 text-sm font-medium text-gray-900">{drawing.file_name}</td>
                        <td className="px-5 py-4 text-sm text-gray-500">{new Date(drawing.created_at).toLocaleDateString()}</td>
                        <td className="px-5 py-4 text-sm">
                          {drawing.errors_found > 0 ? (
                            <span className="inline-flex items-center gap-1 px-2 py-1 bg-red-100 text-red-700 rounded-full text-xs">
                              <span className="w-1.5 h-1.5 bg-red-500 rounded-full"></span>
                              {drawing.errors_found}
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 px-2 py-1 bg-green-100 text-green-700 rounded-full text-xs">
                              <span className="w-1.5 h-1.5 bg-green-500 rounded-full"></span>
                              Valid
                            </span>
                          )}
                        </td>
                        <td className="px-5 py-4 text-sm">
                          <button className="text-blue-600 hover:text-blue-800 font-medium">View Results</button>
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={4} className="px-5 py-8 text-center text-gray-500">
                        No drawings processed yet
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* RIGHT COLUMN - Stats + Error Breakdown + BOM Highlights */}
          <div className="col-span-12 lg:col-span-3">
            {/* Summary Stats Cards - 2x4 Grid */}
            <div className="grid grid-cols-2 gap-3 mb-6">
              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-blue-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.total}</p>
                  <p className="text-xs text-gray-500">Total Drawings</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-orange-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-orange-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.errors}</p>
                  <p className="text-xs text-gray-500">Errors Detected</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-green-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.boms}</p>
                  <p className="text-xs text-gray-500">BOMs Generated</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-purple-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.pending}</p>
                  <p className="text-xs text-gray-500">Pending</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-cyan-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.validated}</p>
                  <p className="text-xs text-gray-500">Validated</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-red-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.rejected}</p>
                  <p className="text-xs text-gray-500">Rejected</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-yellow-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-yellow-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.inProgress}</p>
                  <p className="text-xs text-gray-500">In Progress</p>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-md border border-gray-100 p-3 flex items-center gap-2">
                <div className="w-9 h-9 rounded-lg bg-indigo-100 flex items-center justify-center">
                  <svg className="w-4 h-4 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" />
                  </svg>
                </div>
                <div>
                  <p className="text-lg font-bold text-gray-900">{stats.processing}</p>
                  <p className="text-xs text-gray-500">Processing</p>
                </div>
              </div>
            </div>

            {/* Error Breakdown */}
            <div className="bg-white rounded-xl shadow-md border border-gray-100 p-5 mb-6">
              <h3 className="text-sm font-semibold text-gray-900 mb-4">Error Breakdown</h3>
              <ul className="space-y-3">
                {errorBreakdown.map((item, index) => (
                  <li key={index} className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }}></span>
                      <span className="text-sm text-gray-600">{item.name}</span>
                    </div>
                    <span className="text-sm font-medium text-gray-900">{item.count}</span>
                  </li>
                ))}
                {errorBreakdown.length === 0 && (
                  <li className="flex items-center justify-between">
                    <span className="text-sm text-gray-400">No errors</span>
                    <span className="text-sm font-medium text-gray-400">0</span>
                  </li>
                )}
              </ul>
            </div>

            {/* BOM Highlights */}
            <div className="bg-white rounded-xl shadow-md border border-gray-100 p-5">
              <h3 className="text-sm font-semibold text-gray-900 mb-4">BOM Highlights</h3>
              <ul className="space-y-3 mb-4">
                {bomHighlights.map((item, index) => (
                  <li key={index} className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">{item.name}</span>
                    <span className="text-sm font-semibold text-blue-600">{item.count}</span>
                  </li>
                ))}
                {bomHighlights.length === 0 && (
                  <li className="flex items-center justify-between">
                    <span className="text-sm text-gray-400">No materials yet</span>
                    <span className="text-sm font-medium text-gray-400">0</span>
                  </li>
                )}
              </ul>
              <button
                onClick={handleDownloadBOM}
                disabled={!canGenerateBOM}
                className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl text-sm font-medium text-white transition-colors"
              >
                Download All BOMs
              </button>
            </div>
          </div>
        </div>
        )}

        {/* History Tab */}
        {activeTab === 'history' && (
          <div className="bg-white rounded-xl shadow-md border border-gray-100 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Processing History</h2>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">File Name</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Errors</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">BOM Items</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {processedDrawings.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                        No drawings processed yet. Upload a drawing to get started.
                      </td>
                    </tr>
                  ) : (
                    processedDrawings.map((drawing) => (
                      <tr key={drawing.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-sm text-gray-900">{drawing.file_name}</td>
                        <td className="px-4 py-3 text-sm text-gray-500">
                          {drawing.created_at ? new Date(drawing.created_at).toLocaleDateString() : '-'}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                            drawing.status === 'validated' ? 'bg-green-100 text-green-800' :
                            drawing.status === 'rejected' ? 'bg-red-100 text-red-800' :
                            'bg-yellow-100 text-yellow-800'
                          }`}>
                            {drawing.status || 'pending'}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-500">{drawing.errors_found || 0}</td>
                        <td className="px-4 py-3 text-sm text-gray-500">-</td>
                        <td className="px-4 py-3">
                          <button 
                            onClick={() => handleViewDetails(drawing)}
                            className="text-blue-600 hover:text-blue-800 text-sm font-medium"
                          >
                            View Details
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Metrics Tab */}
        {activeTab === 'metrics' && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-md border border-gray-100 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Error Analysis</h2>
              {errorBreakdown.length === 0 ? (
                <p className="text-gray-500">No error data available yet.</p>
              ) : (
                <div className="space-y-3">
                  {errorBreakdown.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }}></div>
                        <span className="text-sm text-gray-700">{item.name}</span>
                      </div>
                      <span className="text-sm font-medium text-gray-900">{item.count}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white rounded-xl shadow-md border border-gray-100 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Material Highlights</h2>
              {bomHighlights.length === 0 ? (
                <p className="text-gray-500">No BOM data available yet.</p>
              ) : (
                <div className="space-y-3">
                  {bomHighlights.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between">
                      <span className="text-sm text-gray-700">{item.name}</span>
                      <span className="text-sm font-medium text-gray-900">{item.count} items</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

      </main>

      {/* View Details Modal */}
      {showDetailsModal && selectedDrawing && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[80vh] overflow-y-auto">
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-semibold text-gray-900">Drawing Details</h2>
                <button 
                  onClick={() => setShowDetailsModal(false)}
                  className="text-gray-400 hover:text-gray-600 text-2xl"
                >
                  &times;
                </button>
              </div>

              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm text-gray-500">File Name</p>
                    <p className="font-medium text-gray-900">{selectedDrawing.file_name}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Status</p>
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                      selectedDrawing.status === 'validated' ? 'bg-green-100 text-green-800' :
                      selectedDrawing.status === 'rejected' ? 'bg-red-100 text-red-800' :
                      'bg-yellow-100 text-yellow-800'
                    }`}>
                      {selectedDrawing.status || 'pending'}
                    </span>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Date</p>
                    <p className="font-medium text-gray-900">
                      {selectedDrawing.created_at ? new Date(selectedDrawing.created_at).toLocaleString() : '-'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">ID</p>
                    <p className="font-medium text-gray-900">{selectedDrawing.id}</p>
                  </div>
                </div>

                {selectedDrawing.boms && selectedDrawing.boms.length > 0 && (
                  <div className="mt-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">BOM Items</h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead className="bg-gray-50">
                          <tr>
                            <th className="px-3 py-2 text-left">Part #</th>
                            <th className="px-3 py-2 text-left">Name</th>
                            <th className="px-3 py-2 text-left">Material</th>
                            <th className="px-3 py-2 text-right">Qty</th>
                            <th className="px-3 py-2 text-left">Unit</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-200">
                          {selectedDrawing.boms.map((bom: any, idx: number) => (
                            <tr key={idx}>
                              <td className="px-3 py-2">{bom.part_number}</td>
                              <td className="px-3 py-2">{bom.part_name}</td>
                              <td className="px-3 py-2">{bom.material || '-'}</td>
                              <td className="px-3 py-2 text-right">{bom.quantity}</td>
                              <td className="px-3 py-2">{bom.unit}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {selectedDrawing.validation_result && (
                  <div className="mt-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Analysis Result</h3>
                    {(() => {
                      try {
                        const result = typeof selectedDrawing.validation_result === 'string' 
                          ? JSON.parse(selectedDrawing.validation_result) 
                          : selectedDrawing.validation_result;
                        return (
                          <div className="bg-gray-50 rounded-lg p-4">
                            <p className="text-sm"><span className="font-medium">Status:</span> {result.status}</p>
                            <p className="text-sm"><span className="font-medium">Message:</span> {result.message || '-'}</p>
                            {result.bom && (
                              <p className="text-sm"><span className="font-medium">BOM Items:</span> {result.bom.total_items || 0}</p>
                            )}
                            {result.errors && (
                              <p className="text-sm"><span className="font-medium">Errors:</span> {result.errors.total_errors || 0}</p>
                            )}
                          </div>
                        );
                      } catch {
                        return <p className="text-gray-500">No valid result data</p>;
                      }
                    })()}
                  </div>
                )}
              </div>

              <div className="mt-6 flex justify-end">
                <button 
                  onClick={() => setShowDetailsModal(false)}
                  className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProfessionalDashboard;
