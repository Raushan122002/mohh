import './Loading.css';

interface LoadingProps {
  size?: 'small' | 'medium' | 'large';
  fullScreen?: boolean;
  message?: string;
}

export const Loading = ({ size = 'medium', fullScreen = false, message }: LoadingProps) => {
  const spinnerClass = `loading-spinner-container ${size} ${fullScreen ? 'fullscreen' : ''}`;

  return (
    <div className={spinnerClass}>
      <div className="loading-spinner">
        <div className="spinner-ring"></div>
        <div className="spinner-ring"></div>
        <div className="spinner-ring"></div>
      </div>
      {message && <p className="loading-message">{message}</p>}
    </div>
  );
};

export default Loading;