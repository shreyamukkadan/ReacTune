import './Login.css';
import {initiateLogin} from "./SpotifyAuth.jsx";
import { spotifyRedirectUri } from "./consts.jsx";

const Login = () => {
  const handleLogin = async () => {
    const clientID = import.meta.env.VITE_SPOTIFY_CLIENT_ID;
    const scopes = [
      "user-read-private",
      "user-read-email",
      "user-library-read",
      "user-read-recently-played",
      "user-modify-playback-state",
      "user-read-currently-playing",
      "user-read-playback-state",
      "user-top-read"
    ];

    await initiateLogin(clientID, spotifyRedirectUri(), scopes);
  };

  return (
    <div className="login-button">
      <button onClick={handleLogin} className="btn-spotify">
        Log in with Spotify
      </button>
    </div>
  );
};

export default Login;

