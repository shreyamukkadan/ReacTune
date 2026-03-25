import PropTypes from "prop-types";

const ROWS = [
    { key: "eeg", label: "EEG (brain bands)" },
    { key: "activity", label: "Activity (wearable)" },
    { key: "hrv", label: "HRV (heart)" },
];

export default function SensorStatusBar({ sensors = null }) {
    const allOk =
        sensors &&
        ROWS.every(({ key }) => sensors[key] === true);

    return (
        <div className="sensor-status-bar" role="status" aria-live="polite">
            <div className="sensor-status-bar__title">Sensor streams</div>
            <div className="sensor-status-bar__summary">
                {sensors == null ? (
                    <span className="sensor-status-bar__badge sensor-status-bar__badge--pending">
                        Waiting for live data…
                    </span>
                ) : allOk ? (
                    <span className="sensor-status-bar__badge sensor-status-bar__badge--ok">
                        All sensors live
                    </span>
                ) : (
                    <span className="sensor-status-bar__badge sensor-status-bar__badge--warn">
                        Some sensors offline or stale
                    </span>
                )}
            </div>
            <ul className="sensor-status-bar__list">
                {ROWS.map(({ key, label }) => {
                    const pending = sensors == null;
                    const ok = sensors != null && sensors[key] === true;
                    const dotClass = pending
                        ? " sensor-dot--pending"
                        : ok
                          ? " sensor-dot--ok"
                          : " sensor-dot--bad";
                    const title = pending
                        ? "Status pending"
                        : ok
                          ? "Receiving data"
                          : "No recent data";
                    return (
                        <li key={key} className="sensor-status-bar__item">
                            <span
                                className={"sensor-dot" + dotClass}
                                title={title}
                                aria-hidden
                            />
                            <span className="sensor-status-bar__label">{label}</span>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
}

SensorStatusBar.propTypes = {
    sensors: PropTypes.shape({
        eeg: PropTypes.bool,
        activity: PropTypes.bool,
        hrv: PropTypes.bool,
    }),
};
