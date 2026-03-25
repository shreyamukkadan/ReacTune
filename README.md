## Neuro Feedback Music
![Example image](/images/example.png)

## Run App

### Backend
#### Run backend
```shell
# create virtual environment & install dependencies
make install
# run
make run
```

### Frontend
#### Create `.env` file in `./frontend`
```shell
VITE_SPOTIFY_CLIENT_ID=''  # from Spotify Developer Dashboard 
VITE_BACKEND_WEBSOCKET_URL='ws://localhost:8000'
```
#### Run backend
```shell
# install dependencies (make sure you have NPM installed)
cd frontend
npm install --force

# run
npm run dev
```

## TODOs
- Recommendations based on multiple selects (e.g. calm & relaxing + high energy & adventurous)
