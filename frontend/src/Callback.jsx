import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAccessToken } from './SpotifyAuth.jsx';
import { spotifyRedirectUri } from './consts.jsx';

const Callback = () => {
  const navigate = useNavigate();
  const called = useRef(false);

  useEffect(() => {
    const fetchToken = async () => {
      if (called.current) return;
      called.current = true;

      const args = new URLSearchParams(window.location.search);
      const code = args.get('code');

      if (code) {
        try {
          const clientId = import.meta.env.VITE_SPOTIFY_CLIENT_ID;
          await getAccessToken(clientId, code, spotifyRedirectUri());
          navigate('/app');
        } catch (error) {
          console.error("Token exchange failed", error);
          navigate('/');
        }
      } else {
        navigate('/');
      }
    };

    fetchToken();
  }, [navigate]);

  return <div>Authenticating...</div>;
};

export default Callback;
