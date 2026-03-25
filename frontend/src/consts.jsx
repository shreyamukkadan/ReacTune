/** Must match a redirect URI registered for your app in the Spotify Developer Dashboard. */
export const spotifyRedirectUri = () => `${window.location.origin}/callback`;

export const brainDataKeys = ["alpha", "beta", "theta"];
export const MAX_DATA_POINTS = 200;
export const MAX_HEATMAP_POINTS = 72;

/**
 * Backend uses these when there is no BCI sample (`streaming_loop.py`: if `get_latest_bci()` is empty,
 * alpha/beta/theta are set to 0.0). The heatmap can show the same flat values before any WebSocket
 * messages arrive.
 */
export const NO_SIGNAL_ALPHA_BETA_THETA = { alpha: 0, beta: 0, theta: 0 };
export const backendUrl = import.meta.env.VITE_BACKEND_WEBSOCKET_URL;

/** Spotify market codes — pick where music is licensed; narrows language/region of suggestions */
export const spotifyMarketOptions = [
    { code: "US", label: "United States" },
    { code: "GB", label: "United Kingdom" },
    { code: "CA", label: "Canada" },
    { code: "AU", label: "Australia" },
    { code: "DE", label: "Germany" },
    { code: "FR", label: "France" },
    { code: "ES", label: "Spain" },
    { code: "IT", label: "Italy" },
    { code: "BR", label: "Brazil" },
    { code: "MX", label: "Mexico" },
    { code: "JP", label: "Japan" },
    { code: "KR", label: "South Korea" },
    { code: "IN", label: "India" },
    { code: "NL", label: "Netherlands" },
    { code: "SE", label: "Sweden" },
];
