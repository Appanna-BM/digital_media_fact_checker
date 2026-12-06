document.addEventListener("DOMContentLoaded", function () {

    const filter = document.getElementById("timeFilter");

    if (filter) {

        filter.addEventListener("change", function () {

            console.log(
                "Selected time range:",
                this.value
            );

        });

    }

});