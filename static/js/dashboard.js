/* =========================================================
   CaneVision AI Dashboard
   Dashboard Data Controller
   ========================================================= */


/* =========================
   GLOBAL VARIABLES
   ========================= */

let moistureChart = null;


/* =========================
   HELPER FUNCTIONS
   ========================= */

function getElement(id) {
    return document.getElementById(id);
}


function setText(id, value) {
    const element = getElement(id);

    if (element) {
        element.textContent = value;
    }
}


function setStatusClass(element, status) {

    if (!element) {
        return;
    }

    element.classList.remove(
        "status-good",
        "status-warning",
        "status-critical",
        "status-info"
    );

    if (!status) {
        return;
    }

    const value = status.toString().toLowerCase();

    if (
        value.includes("critical") ||
        value.includes("danger")
    ) {
        element.classList.add("status-critical");
    }

    else if (
        value.includes("warning") ||
        value.includes("moderate") ||
        value.includes("low") ||
        value.includes("attention")
    ) {
        element.classList.add("status-warning");
    }

    else if (
        value.includes("good") ||
        value.includes("healthy") ||
        value.includes("optimal") ||
        value.includes("online") ||
        value.includes("live")
    ) {
        element.classList.add("status-good");
    }

    else {
        element.classList.add("status-info");
    }
}


/* =========================
   LOAD MAIN SYSTEM DATA
   ========================= */

async function loadSystemData() {

    try {

        const response = await fetch(
            "/data?t=" + Date.now()
        );

        if (!response.ok) {
            throw new Error(
                "Unable to load system data"
            );
        }

        const data = await response.json();

        updateDashboard(data);

        setText(
            "system-status",
            "System Online"
        );

        setStatusClass(
            getElement("system-status"),
            "online"
        );

    }

    catch (error) {

        console.error(
            "System data error:",
            error
        );

        setText(
            "system-status",
            "Backend Offline"
        );

        setStatusClass(
            getElement("system-status"),
            "critical"
        );
    }
}


/* =========================
   UPDATE DASHBOARD
   ========================= */

function updateDashboard(data) {

    updateDisease(data);
    updateMoisture(data);
    updateWeather(data);
    updateAIRecommendation(data);
    updateOptimization(data);
}


/* =========================
   DISEASE
   ========================= */

function updateDisease(data) {

    const ai = data.ai_agent || {};

    const disease =
        ai.disease || "Unknown";

    const confidence =
        Number(ai.confidence || 0);

    const confidenceStatus =
        ai.confidence_status || "Unknown";


    setText(
        "disease-name",
        disease
    );


    setText(
        "disease-confidence",
        confidence.toFixed(2) + " %"
    );


    const confidenceBar =
        getElement("confidence-bar");

    if (confidenceBar) {

        const safeConfidence =
            Math.max(
                0,
                Math.min(
                    100,
                    confidence
                )
            );

        confidenceBar.style.width =
            safeConfidence + "%";
    }


    setText(
        "disease-status",
        confidenceStatus
    );

    setStatusClass(
        getElement("disease-status"),
        confidenceStatus
    );
}


/* =========================
   SOIL MOISTURE
   ========================= */

function updateMoisture(data) {

    const ai = data.ai_agent || {};

    const moistureData =
        ai.soil_moisture || {};


    const moisture =
        Number(
            moistureData.moisture_percent || 0
        );

    const raw =
        moistureData.raw_value;

    const voltage =
        moistureData.voltage;


    setText(
        "moisture-value",
        moisture.toFixed(2) + " %"
    );


    setText(
        "moisture-raw",
        raw !== undefined
            ? raw
            : "--"
    );


    setText(
        "moisture-voltage",
        voltage !== undefined
            ? Number(voltage).toFixed(3) + " V"
            : "-- V"
    );


    let status = "Good";

    if (moisture < 30) {
        status = "Low";
    }

    else if (moisture > 85) {
        status = "High";
    }


    setText(
        "moisture-status",
        status
    );


    setStatusClass(
        getElement("moisture-status"),
        status
    );
}


/* =========================
   WEATHER
   ========================= */

function updateWeather(data) {

    const weather =
        data.weather || {};


    const status =
        weather.status || "Unavailable";

    const temperature =
        weather.temperature_c;

    const humidity =
        weather.humidity_percent;

    const feelsLike =
        weather.feels_like_c;

    const rain =
        weather.rain_mm;

    const description =
        weather.weather || "Unknown";


    setText(
        "weather-status",
        status
    );


    setText(
        "temperature",
        temperature !== undefined
            ? Number(temperature).toFixed(1) + " °C"
            : "-- °C"
    );


    setText(
        "humidity",
        humidity !== undefined
            ? Number(humidity).toFixed(0) + " %"
            : "-- %"
    );


    setText(
        "feels-like",
        feelsLike !== undefined
            ? Number(feelsLike).toFixed(1) + " °C"
            : "-- °C"
    );


    setText(
        "rain",
        rain !== undefined
            ? Number(rain).toFixed(2) + " mm"
            : "-- mm"
    );


    setText(
        "weather-description",
        description
    );


    setStatusClass(
        getElement("weather-status"),
        status
    );
}


/* =========================
   AI RECOMMENDATION
   ========================= */

function updateAIRecommendation(data) {

    const ai =
        data.ai_agent || {};


    setText(
        "ai-recommendation",
        ai.action ||
        "No recommendation available."
    );


    setText(
        "ai-condition",
        ai.condition ||
        "Crop condition unavailable."
    );
}


/* =========================
   CROP OPTIMIZATION
   ========================= */

function updateOptimization(data) {

    const optimization =
        data.yield_optimization || {};


    const status =
        optimization.status ||
        "Unknown";

    const condition =
        optimization.condition ||
        "Crop condition unavailable.";


    setText(
        "crop-status",
        status
    );


    setText(
        "crop-condition",
        condition
    );


    setText(
        "optimization-status",
        status
    );


    setStatusClass(
        getElement("crop-status"),
        status
    );


    setStatusClass(
        getElement("optimization-status"),
        status
    );
}


/* =========================
   CAMERA STATUS
   ========================= */

async function loadCameraStatus() {

    try {

        const response = await fetch(
            "/camera-status?t=" + Date.now()
        );

        if (!response.ok) {
            throw new Error(
                "Camera status unavailable"
            );
        }

        const data =
            await response.json();


        if (data.exists) {

            setText(
                "camera-status",
                "Camera Online"
            );

            setStatusClass(
                getElement("camera-status"),
                "online"
            );


            if (data.timestamp) {

                setText(
                    "image-time",
                    "Last capture: " +
                    data.timestamp
                );
            }

        }

        else {

            setText(
                "camera-status",
                "No Image"
            );

            setStatusClass(
                getElement("camera-status"),
                "critical"
            );
        }

    }

    catch (error) {

        console.error(
            "Camera status error:",
            error
        );

        setText(
            "camera-status",
            "Camera Offline"
        );

        setStatusClass(
            getElement("camera-status"),
            "critical"
        );
    }
}


/* =========================
   REFRESH CAMERA IMAGE
   ========================= */

function refreshCameraImage() {

    const image =
        getElement("latest-image");

    if (!image) {
        return;
    }

    image.src =
        "/latest-image?t=" +
        Date.now();
}


/* =========================
   LOAD MOISTURE HISTORY
   ========================= */

async function loadMoistureHistory() {

    try {

        const response = await fetch(
            "/moisture-history?t=" + Date.now()
        );

        if (!response.ok) {
            throw new Error(
                "Moisture history unavailable"
            );
        }

        const history =
            await response.json();

        updateMoistureChart(history);

    }

    catch (error) {

        console.error(
            "Moisture history error:",
            error
        );
    }
}


/* =========================
   MOISTURE CHART
   ========================= */

function updateMoistureChart(history) {

    const canvas =
        getElement("moisture-chart");

    if (!canvas) {
        return;
    }


    if (!Array.isArray(history)) {
        return;
    }


    const labels = [];
    const values = [];


    history.forEach(row => {

        if (
            row.timestamp === undefined ||
            row.moisture_percent === undefined
        ) {
            return;
        }


        labels.push(
            formatChartTime(row.timestamp)
        );


        values.push(
            Number(row.moisture_percent)
        );

    });


    if (moistureChart) {

        moistureChart.data.labels =
            labels;

        moistureChart.data.datasets[0].data =
            values;

        moistureChart.update();

        return;
    }


    moistureChart =
        new Chart(canvas, {

            type: "line",

            data: {

                labels: labels,

                datasets: [{

                    label: "Soil Moisture (%)",

                    data: values,

                    tension: 0.35,

                    fill: true,

                    borderWidth: 2,

                    pointRadius: 2,

                    pointHoverRadius: 5
                }]
            },


            options: {

                responsive: true,

                maintainAspectRatio: false,

                interaction: {

                    intersect: false,

                    mode: "index"
                },


                plugins: {

                    legend: {

                        labels: {

                            color: "#9aaca2",

                            font: {

                                family: "Poppins",

                                size: 11
                            }
                        }
                    }
                },


                scales: {

                    x: {

                        ticks: {

                            color: "#687b71",

                            maxTicksLimit: 8,

                            font: {

                                family: "Poppins",

                                size: 9
                            }
                        },

                        grid: {

                            color:
                                "rgba(255,255,255,0.04)"
                        }
                    },


                    y: {

                        min: 0,

                        max: 100,

                        ticks: {

                            color: "#687b71",

                            callback: function(value) {

                                return value + "%";

                            },

                            font: {

                                family: "Poppins",

                                size: 9
                            }
                        },

                        grid: {

                            color:
                                "rgba(255,255,255,0.04)"
                        }
                    }
                }
            }
        });
}


/* =========================
   FORMAT GRAPH TIME
   ========================= */

function formatChartTime(timestamp) {

    if (!timestamp) {
        return "";
    }


    const date =
        new Date(timestamp);


    if (isNaN(date.getTime())) {
        return timestamp;
    }


    return date.toLocaleTimeString(
        [],
        {
            hour: "2-digit",
            minute: "2-digit"
        }
    );
}


/* =========================
   ALERT SYSTEM
   ========================= */

function updateAlerts(data) {

    const container =
        getElement("alerts-container");

    const countElement =
        getElement("alert-count");


    if (!container) {
        return;
    }


    const alerts = [];


    const ai =
        data.ai_agent || {};

    const moistureData =
        ai.soil_moisture || {};

    const moisture =
        Number(
            moistureData.moisture_percent || 0
        );


    const optimization =
        data.yield_optimization || {};

    const optimizationStatus =
        optimization.status || "";


    const disease =
        ai.disease || "";


    const confidence =
        Number(ai.confidence || 0);


    /* Low moisture */

    if (moisture < 30) {

        alerts.push({

            type: "danger",

            message:
                "Low soil moisture – irrigation may be required."
        });
    }


    /* Disease */

    if (
        disease !== "Healthy" &&
        disease !== "" &&
        confidence >= 70
    ) {

        alerts.push({

            type: "warning",

            message:
                disease +
                " detected with " +
                confidence.toFixed(1) +
                "% confidence."
        });
    }


    /* Low confidence */

    if (
        confidence > 0 &&
        confidence < 70
    ) {

        alerts.push({

            type: "warning",

            message:
                "Disease detection confidence is low. A clearer crop image may be required."
        });
    }


    /* Optimization */

    if (
        optimizationStatus === "CRITICAL"
    ) {

        alerts.push({

            type: "danger",

            message:
                "Crop optimization status is CRITICAL."
        });
    }


    /* No alerts */

    if (alerts.length === 0) {

        container.innerHTML =
            '<p class="no-alert">' +
            'No alerts currently.' +
            '</p>';

        setText(
            "alert-count",
            "0"
        );

        return;
    }


    /* Display alerts */

    container.innerHTML = "";


    alerts.forEach(alert => {

        const div =
            document.createElement("div");

        div.className =
            "alert alert-" +
            alert.type;

        div.textContent =
            alert.message;

        container.appendChild(div);
    });


    setText(
        "alert-count",
        alerts.length.toString()
    );
}


/* =========================
   INITIAL DASHBOARD LOAD
   ========================= */

async function refreshDashboard() {

    await loadSystemData();

    await loadCameraStatus();

    await loadMoistureHistory();
}


/* =========================
   START DASHBOARD
   ========================= */

document.addEventListener(
    "DOMContentLoaded",
    function() {

        refreshDashboard();


        /*
         * Refresh system data every 5 seconds.
         */

        setInterval(
            loadSystemData,
            5000
        );


        /*
         * Refresh camera status every 5 seconds.
         */

        setInterval(
            loadCameraStatus,
            5000
        );


        /*
         * Refresh latest image every 10 seconds.
         */

        setInterval(
            refreshCameraImage,
            10000
        );


        /*
         * Refresh moisture graph every 10 seconds.
         */

        setInterval(
            loadMoistureHistory,
            10000
        );

    }
);
