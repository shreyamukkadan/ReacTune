import Chart from "react-apexcharts";
import PropTypes from "prop-types";
import { useMemo } from "react";
import {
    brainDataKeys,
    MAX_HEATMAP_POINTS,
    NO_SIGNAL_ALPHA_BETA_THETA,
} from "../../consts.jsx";
import "./Chart.css";

function formatTick(t) {
    if (!(t instanceof Date) || Number.isNaN(t.getTime())) return "";
    return t.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function buildPlaceholderBrainData() {
    const n = Math.min(24, MAX_HEATMAP_POINTS);
    const now = Date.now();
    const timestamps = Array.from({ length: n }, (_, i) => new Date(now - (n - 1 - i) * 500));
    const data = brainDataKeys.map((name) => ({
        name,
        data: Array(n).fill(NO_SIGNAL_ALPHA_BETA_THETA[name]),
    }));
    return { timestamp: timestamps, data };
}

export default function BrainHeatmap({ brainData, affectHistory = [] }) {
    const { options, series, placeholderNote } = useMemo(() => {
        const len = brainData.timestamp.length;
        const effective = len === 0 ? buildPlaceholderBrainData() : brainData;
        const effectiveAffect =
            len === 0 ? Array(Math.min(24, MAX_HEATMAP_POINTS)).fill(null) : affectHistory;

        const effLen = effective.timestamp.length;
        const take = Math.min(effLen, MAX_HEATMAP_POINTS);
        const start = effLen - take;
        const ts = effective.timestamp.slice(start);

        const categories = ts.map((t, i) => formatTick(t) || `${i}`);

        const normalizeBand = (arr) => {
            if (!arr.length) return arr;
            const mx = Math.max(...arr, 1e-9);
            const mn = Math.min(...arr);
            const span = mx - mn || 1;
            return arr.map((v) => ((v - mn) / span) * 100);
        };

        const bandRows = brainDataKeys.map((key) => {
            const raw = effective.data.find((d) => d.name === key)?.data ?? [];
            const slice = raw.slice(start);
            return {
                name: key,
                data: categories.map((x, j) => ({
                    x,
                    y: Math.round(normalizeBand(slice)[j] ?? 0),
                })),
            };
        });

        const affSlice = (effectiveAffect ?? []).slice(start);
        const affectedRow = {
            name: "affected (100 = yes)",
            data: categories.map((x, j) => {
                const a = affSlice[j];
                let y = 50;
                if (a === true) y = 100;
                else if (a === false) y = 0;
                return { x, y };
            }),
        };

        const ser = [affectedRow, ...bandRows];

        const opts = {
            chart: {
                type: "heatmap",
                background: "var(--light-black)",
                foreColor: "var(--light-grey)",
                toolbar: { show: false },
                animations: { enabled: false },
            },
            dataLabels: { enabled: false },
            plotOptions: {
                heatmap: {
                    shadeIntensity: 0.65,
                    colorScale: {
                        ranges: [
                            { from: 0, to: 33, color: "#2e86de" },
                            { from: 34, to: 66, color: "#f4f6f7" },
                            { from: 67, to: 100, color: "#c0392b" },
                        ],
                    },
                },
            },
            xaxis: {
                type: "category",
                categories,
                labels: {
                    rotate: -45,
                    rotateAlways: take > 24,
                    style: { colors: "#c8c8c8", fontSize: "10px" },
                },
            },
            yaxis: { show: true },
            tooltip: {
                theme: "dark",
                y: {
                    formatter(val, opts) {
                        const row = ser[opts.seriesIndex]?.name ?? "";
                        if (String(row).startsWith("affected")) {
                            if (val <= 33) return "not affected";
                            if (val >= 67) return "affected";
                            return "calibrating…";
                        }
                        return `${Math.round(val)} (normalized band)`;
                    },
                },
            },
            grid: { padding: { right: 8 } },
            legend: { show: true, position: "bottom", labels: { colors: "#c8c8c8" } },
        };

        return {
            options: opts,
            series: ser,
            placeholderNote:
                len === 0
                    ? "No samples received yet — flat bands match backend no-signal defaults (α, β, θ = 0)."
                    : null,
        };
    }, [brainData, affectHistory]);

    if (!series.length) {
        return <div className="brain-heatmap-placeholder">Waiting for data…</div>;
    }

    return (
        <div className="brain-heatmap-wrap">
            {placeholderNote ? (
                <p className="brain-heatmap-placeholder-note" role="status">
                    {placeholderNote}
                </p>
            ) : null}
            <Chart options={options} series={series} type="heatmap" height={320} width={640} />
        </div>
    );
}

BrainHeatmap.propTypes = {
    brainData: PropTypes.shape({
        timestamp: PropTypes.arrayOf(PropTypes.instanceOf(Date)).isRequired,
        data: PropTypes.arrayOf(
            PropTypes.shape({
                name: PropTypes.oneOf(brainDataKeys).isRequired,
                data: PropTypes.arrayOf(PropTypes.number).isRequired,
            })
        ).isRequired,
    }).isRequired,
    affectHistory: PropTypes.array,
};
