document.addEventListener('DOMContentLoaded', (event) => {
    // DOM Loaded Events
    const html = document.documentElement;

    // Change Theme button - Get current theme from local cache or otherwise get preferred theme from browser, then set button to toggle
    const loaded_theme = localStorage.getItem("theme") || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    html.setAttribute("data-bs-theme", loaded_theme);
    const change_theme_btn = html.querySelector("#change-theme-btn");
    const theme_icon = change_theme_btn.querySelector("#theme-icon");
    theme_icon.innerText = loaded_theme === "dark" ? "🌙" : "☀️";
    change_theme_btn.addEventListener("click", (e) => {
        const next = html.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
        html.style.viewTransitionName = "changing-theme";
        if (document.startViewTransition) {
            const xPosition = `${e.clientX / window.innerWidth * 100}%`;
            const yPosition = `${e.clientY / window.innerHeight * 100}%`;
            html.style.setProperty('--theme-button-cord', `${xPosition} ${yPosition}`);
            document.startViewTransition(() => {
                html.setAttribute("data-bs-theme", next);
                theme_icon.innerText = next === "dark" ? "🌙" : "☀️";
                localStorage.setItem("theme", next);
            });
        } else {
            html.setAttribute("data-bs-theme", next);
            theme_icon.innerText = next === "dark" ? "🌙" : "☀️";
            localStorage.setItem("theme", next);
        }
    });

    // Translate Buttons
    document.querySelectorAll("[data-translate]").forEach(function(translate_parent){
        translate_parent.querySelectorAll("[data-translate-me]").forEach(function(translate_item){
            const translate_type = translate_parent.dataset.translateType;
            const translate_id = translate_parent.dataset.translateId
            const translate_lang = translate_parent.dataset.translateLang;
            if ('translateButton' in translate_item.dataset) {
                // Add a translate & untranslate button after this element.
                translate_item.after(create_translate_button(translate_type, translate_id, translate_lang, true)); // Translate
                translate_item.after(create_translate_button(translate_type, translate_id, translate_lang, false)); // Untranslate
                // Add a line break after translate element to force button to newline
                translate_item.after(document.createElement('br'));
            }
        });
    });
});