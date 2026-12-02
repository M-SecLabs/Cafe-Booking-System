(function () {
    var burger = document.getElementById("burgerBtn");
    var nav = document.getElementById("navLinks");
    if (burger && nav) {
        burger.addEventListener("click", function () {
            var open = nav.classList.toggle("open");
            burger.setAttribute("aria-expanded", open ? "true" : "false");
        });
        nav.addEventListener("click", function (e) {
            if (e.target.tagName === "A") {
                nav.classList.remove("open");
                burger.setAttribute("aria-expanded", "false");
            }
        });
    }

    // CSP-safe confirmation for destructive actions (replaces inline onsubmit).
    var forms = document.querySelectorAll("form[data-confirm]");
    forms.forEach(function (f) {
        f.addEventListener("submit", function (e) {
            if (!window.confirm(f.getAttribute("data-confirm"))) {
                e.preventDefault();
            }
        });
    });
})();
