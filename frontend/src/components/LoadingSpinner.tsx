export function LoadingSpinner() {
    return (
        <div className="loading-spinner">
            <div className="spinner"></div>
            <p>Carregando...</p>
        </div>
    );
}

export function LoadingOverlay() {
    return (
        <div className="loading-overlay">
            <LoadingSpinner />
        </div>
    );
}
