document.addEventListener("DOMContentLoaded", function () {
    const dataNode = document.getElementById("sourceDistributionData");
    const canvas = document.getElementById("sourceDistributionChart");

    if (!dataNode || !canvas || typeof Chart === "undefined") {
        return;
    }

    let distribution = [];
    try {
        distribution = JSON.parse(dataNode.textContent || "[]");
    } catch (err) {
        return;
    }

    if (!Array.isArray(distribution) || distribution.length === 0) {
        return;
    }

    const palette = ["#4175e8", "#8462e8", "#26a66b", "#f19a45", "#e05a6d"];
    const topItems = distribution.slice(0, 5);

    new Chart(canvas, {
        type: "doughnut",
        data: {
            labels: topItems.map((d) => d.source),
            datasets: [
                {
                    data: topItems.map((d) => d.count),
                    backgroundColor: topItems.map((_, idx) => palette[idx % palette.length]),
                    borderWidth: 0,
                },
            ],
        },
        options: {
            responsive: false,
            cutout: "66%",
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function (ctx) {
                            const item = topItems[ctx.dataIndex];
                            return `${item.source}: ${item.count} (${item.percentage}%)`;
                        },
                    },
                },
            },
        },
    });
});
