import './App.css'
import {useEffect, useRef, useState} from "react";
import Checkbox from "./components/Checkbox/Checkbox.jsx";
import PlayButton from "./components/Buttons/PlayButton.jsx";
import Queue from "./components/Queue/Queue.jsx";
import BrainHeatmap from "./components/Graph/BrainHeatmap.jsx";
import SensorStatusBar from "./components/SensorStatusBar/SensorStatusBar.jsx";
import { backendUrl, brainDataKeys, MAX_DATA_POINTS, spotifyMarketOptions } from "./consts.jsx";
import RadarChart from "./components/Graph/RadarChart.jsx";
import Slider from "./components/Slider/Slider.jsx";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faBolt } from "@fortawesome/free-solid-svg-icons";

function App() {
    const [brainData, setBrainData] = useState({
        timestamp: [],
        data: brainDataKeys.map(key => ({name: key, data: []})),
    });
    const [affectHistory, setAffectHistory] = useState([]);
    const [checkBoxData, setCheckBoxData] = useState([
        {
            "name": "Self-Exploration & Intellectual",
            "checked": false
        }
    ]);
    const [selectedMarkets, setSelectedMarkets] = useState([]);
    const [isPlaying, setIsPlaying] = useState(false);
    const [queueData, setQueueData] = useState({});
    const [audioFeatures, setAudioFeatures] = useState({radarChart: {}, tempo: undefined});
    const [sliderClicked, setSliderClicked] = useState(false);
    const [tempo, setTempo] = useState("150");
    const [sensorHealth, setSensorHealth] = useState(null);
    const websocket = useRef(null);

    const selectedModes = checkBoxData
        .filter((element) => element.checked)
        .map((element) => element.name);
    const canStartPlayback = selectedModes.length > 0 && selectedMarkets.length > 0;
    const latestAffect = affectHistory.length > 0 ? affectHistory[affectHistory.length - 1] : null;

    const stopPlayback = () => {
        if (websocket.current === null) {
            return;
        }

        websocket.current.send(JSON.stringify({
            stopPlayback: true,
        }));
    }

    const toggleMarket = (code) => {
        setSelectedMarkets((prev) => {
            if (prev.includes(code)) {
                return prev.filter((c) => c !== code);
            }
            return [...prev, code];
        });
    };


    useEffect(() => {
        if (!isPlaying) return;
        setBrainData({
            timestamp: [],
            data: brainDataKeys.map((key) => ({ name: key, data: [] })),
        });
        setAffectHistory([]);
        setSensorHealth(null);
    }, [isPlaying]);

    const handleCheckboxChange = (index) => {
        const newCheckBoxData = [...checkBoxData];
        newCheckBoxData[index].checked = !newCheckBoxData[index].checked;
        setCheckBoxData(newCheckBoxData);

        if (isPlaying) {
            const allUnchecked = newCheckBoxData.every((item) => !item.checked);
            if (allUnchecked) {
                stopPlayback();
                setIsPlaying(false);
            }
        }
    };

    useEffect(() => {
        const startPlayback = () => {
            websocket.current.send(JSON.stringify({
                stopPlayback: null,
                accessToken: localStorage.getItem('spotify_access_token'),
                checked: selectedModes,
                tempo: sliderClicked ? Number(tempo) : null,
                markets: selectedMarkets,
            }));
        }

        if (isPlaying) {
            if (!canStartPlayback) {
                setIsPlaying(false);
                return;
            }

            if (websocket.current === null) {
                console.log("Create new websocket")
                websocket.current = new WebSocket(`${backendUrl}/live-data`);
            } else {
                startPlayback();
            }

            websocket.current.onopen = () => {
                console.log('WebSocket connection opened');
                startPlayback();
            };
            websocket.current.onclose = () => {
                console.log('WebSocket connection closed');
            };
            websocket.current.onmessage = (event) => {
                const message = JSON.parse(event.data);
                switch (message.type) {
                    case 'queueData': {
                        setQueueData(message.data);
                        break;
                    }
                    case 'audioFeatures': {
                        setAudioFeatures(message.data);
                        break;
                    }
                    case 'brainStream': {
                        setBrainData((prevData) => {
                            const newTimestamps = [...prevData.timestamp, new Date(message.data.timestamp)];
                            if (newTimestamps.length > MAX_DATA_POINTS) {
                                newTimestamps.shift();
                            }

                            const newData = brainDataKeys.map(key => {
                                const prevKeyData = prevData.data.find(item => item.name === key).data;
                                const newKeyData = [...prevKeyData, message.data.data[key]];
                                if (newKeyData.length > MAX_DATA_POINTS) {
                                    newKeyData.shift();
                                }
                                return {name: key, data: newKeyData};
                            });

                            return {
                                timestamp: newTimestamps,
                                data: newData,
                            };
                        });
                        const aff = message.data.affected;
                        setAffectHistory((prev) => {
                            const next = [...prev, aff === undefined ? null : aff];
                            if (next.length > MAX_DATA_POINTS) {
                                next.shift();
                            }
                            return next;
                        });
                        if (message.data.sensors && typeof message.data.sensors === "object") {
                            setSensorHealth(message.data.sensors);
                        }
                        break;
                    }
                }
            };

            return () => {
                // TODO
                // websocket.current.close();
            };
        }
    }, [tempo, checkBoxData, isPlaying, sliderClicked, selectedMarkets, canStartPlayback]);


    return <>
        <div className="app-container">
            <div className="left-screen-side">
                <h2>What vibe would you like to have?</h2>
                <div className="checkbox-container">
                    {
                        checkBoxData.map((item, index) => (
                            <Checkbox
                                key={item.name}
                                checked={item.checked}
                                name={item.name}
                                onChange={() => handleCheckboxChange(index)}
                            />
                        ))
                    }
                </div>

                <h3 className="regions-heading">Regions &amp; language</h3>
                <p className="regions-hint">Choose Spotify markets so suggestions match the languages and catalogs you care about.</p>
                <div className="region-chip-row">
                    {spotifyMarketOptions.map(({ code, label }) => (
                        <button
                            key={code}
                            type="button"
                            className={
                                "region-chip" +
                                (selectedMarkets.includes(code) ? " region-chip--on" : "")
                            }
                            onClick={() => toggleMarket(code)}
                        >
                            <span className="region-chip-code">{code}</span>
                            <span className="region-chip-label">{label}</span>
                        </button>
                    ))}
                </div>

                <br/>

                <Slider
                    sliderClicked={sliderClicked}
                    setSliderClicked={setSliderClicked}
                    tempo={tempo}
                    setTempo={setTempo}
                />

                <br/>

                {
                    canStartPlayback ?
                        <>
                            <PlayButton
                                isPlaying={isPlaying}
                                setIsPlaying={setIsPlaying}
                                stopPlayback={stopPlayback}
                            />
                        </> :
                        <div className="regions-hint">Select the mode and at least one region to start playback.</div>
                }

                <br/><br/>

                {
                    isPlaying ?
                        <>
                                <SensorStatusBar sensors={sensorHealth} />
                                <BrainHeatmap brainData={brainData} affectHistory={affectHistory}/>
                                <div className={"affect-status" + (latestAffect === true ? " affect-status--on" : latestAffect === false ? " affect-status--off" : "")}>
                                    {
                                        latestAffect === true
                                            ? "User is currently affected by the reactive music."
                                            : latestAffect === false
                                                ? "User is currently not affected by the reactive music."
                                                : "Reactive effect is still calibrating."
                                    }
                                </div>
                            </> :
                        <></>
                }
            </div>
            {
                isPlaying ? <div className="queue-visualizations">
                        {
                            Object.keys(audioFeatures.radarChart).length > 0 ?
                                <>
                                    <RadarChart data={audioFeatures.radarChart}/>
                                    <div style={{textAlign: "center"}}>
                                        <FontAwesomeIcon icon={faBolt}/>
                                        &nbsp;
                                        <b><span style={{color: "var(--green)"}}>{audioFeatures.tempo}</span> bpm</b>
                                    </div>
                                    <br/>
                                </> :
                                <></>
                        }

                        <Queue data={queueData}/>
                    </div>
                    : <></>
            }
        </div>
    </>
}

export default App
