import { useState } from 'react';
import './AIResults.css';

interface BOMItem {
  part_number: string;
  part_name: string;
  quantity: number;
  material: string;
  unit: string;
  notes: string;
}

interface ErrorItem {
  type: string;
  severity: string;
  description: string;
  location?: string;
  suggestion?: string;
}

interface AIResultsProps {
  status: string;
  bom: {
    items: BOMItem[];
    total_items: number;
    total_quantity: number;
    materials: string[];
  };
  errors: {
    errors: ErrorItem[];
    total_errors: number;
    by_severity: { high: number; medium: number; low: number };
    by_type: Record<string, number>;
  };
  message: string;
  onExportExcel: () => void;
}

const AIResults: React.FC<AIResultsProps> = ({ status, bom, errors, message, onExportExcel }) => {
  const [activeTab, setActiveTab] = useState<'bom' | 'errors'>('bom');
  const hasErrors = status === 'error' || errors.total_errors > 0;

  const getSeverityClass = (severity: string) => {
    switch (severity) {
      case 'High': return 'severity-critical';
      case 'Medium': return 'severity-warning';
      case 'Low': return 'severity-info';
      default: return '';
    }
  };

  return (
    <div className="ai-results">
      <div className="ai-results-header">
        <div className="header-info">
          <h2>
            <span className="icon-ai">🤖</span>
            AI Analysis Results
          </h2>
          <span className="message">{message}</span>
        </div>
        <button className="btn-export" onClick={onExportExcel}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
            <polyline points="7 10 12 15 17 10"/>
            <line x1="12" y1="15" x2="12" y2="3"/>
          </svg>
          Download Excel
        </button>
      </div>

      <div className="results-summary">
        <div className="summary-card bom-summary">
          <div className="summary-icon">📋</div>
          <div className="summary-content">
            <span className="summary-value">{bom.total_items}</span>
            <span className="summary-label">BOM Items</span>
          </div>
          <span className="summary-detail">{bom.total_quantity} total qty</span>
        </div>
        <div className={`summary-card errors-summary ${hasErrors ? 'has-errors' : ''}`}>
          <div className="summary-icon">{hasErrors ? '🔴' : '🟢'}</div>
          <div className="summary-content">
            <span className="summary-value">{hasErrors ? 'Error' : 'Valid'}</span>
            <span className="summary-label">{hasErrors ? 'Issues Found' : 'Drawing OK'}</span>
          </div>
          {hasErrors && (
            <div className="severity-breakdown">
              <span className="high">{errors.by_severity.high} high</span>
              <span className="medium">{errors.by_severity.medium} medium</span>
              <span className="low">{errors.by_severity.low} low</span>
            </div>
          )}
        </div>
      </div>

      <div className="results-tabs">
        {status === 'success' ? (
          <button 
            className={`tab-btn ${activeTab === 'bom' ? 'active' : ''}`}
            onClick={() => setActiveTab('bom')}
          >
            <span className="tab-icon">📋</span>
            Bill of Materials ({bom.total_items})
          </button>
        ) : (
          <button 
            className={`tab-btn ${activeTab === 'errors' ? 'active' : ''}`}
            onClick={() => setActiveTab('errors')}
          >
            <span className="tab-icon">⚠️</span>
            Issues Found {!hasErrors && <span className="tab-badge success">{errors.total_errors}</span>}
          </button>
        )}
      </div>

      <div className="results-content">
        {status === 'success' ? (
          <div className="bom-table-container">
            {bom.items.length > 0 ? (
              <table className="bom-table">
                <thead>
                  <tr>
                    <th>Part Number</th>
                    <th>Part Name</th>
                    <th>Quantity</th>
                    <th>Material</th>
                    <th>Unit</th>
                    <th>Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {bom.items.map((item, index) => (
                    <tr key={index} className="bom-row">
                      <td className="part-number">{item.part_number}</td>
                      <td className="part-name">{item.part_name}</td>
                      <td className="quantity">{item.quantity}</td>
                      <td className="material">{item.material}</td>
                      <td className="unit">{item.unit}</td>
                      <td className="notes">{item.notes || '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="empty-results">
                <span className="empty-icon">📋</span>
                <p>No BOM items found in the drawing</p>
              </div>
            )}
            {bom.materials.length > 0 && (
              <div className="materials-list">
                <h4>Materials Found:</h4>
                <div className="material-tags">
                  {bom.materials.map((mat, idx) => (
                    <span key={idx} className="material-tag">{mat}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="errors-table-container">
            <div className="error-header-banner">
              <h3>🔴 Issues Found in Drawing</h3>
              <p>Work more on this drawing. Fix these parts before BOM generation.</p>
            </div>
            {errors.errors.length > 0 ? (
              <table className="errors-table">
                <thead>
                  <tr>
                    <th>Type</th>
                    <th>Severity</th>
                    <th>Description</th>
                    <th>Suggestion</th>
                  </tr>
                </thead>
                <tbody>
                  {errors.errors.map((error, index) => (
                    <tr key={index} className="error-row">
                      <td className="error-type">{error.type}</td>
                      <td>
                        <span className={`severity-badge ${getSeverityClass(error.severity)}`}>
                          {error.severity}
                        </span>
                      </td>
                      <td className="error-description">{error.description}</td>
                      <td className="error-suggestion">{error.suggestion || '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="empty-results">
                <span className="empty-icon">⚠️</span>
                <p>No issues detected</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default AIResults;