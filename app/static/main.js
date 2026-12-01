(function () {
    var burger = document.getElementById("burgerBtn");
    var nav = document.getElementById("navLinks");
    if (!burger || !nav) return;

    burger.addEventListener("click", function () {
        var open = nav.classList.toggle("open");
        burger.setAttribute("aria-expanded", open ? "true" : "false");
    });

    // Close the menu after a link is chosen
    nav.addEventListener("click", function (e) {
        if (e.target.tagName === "A") {
            nav.classList.remove("open");
            burger.setAttribute("aria-expanded", "false");
        }
    });
})();
