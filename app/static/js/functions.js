/**
 * Performs translation on DOM elements with text not in the users current locale
 * This may involve multiple DOM elements per-object (eg. title & description) which are tagged with "data-translate-me"
 * The parent element for the specific object must be tagged with "data-translate" which triggers the adding of translate buttons.
 * The parent element must also be tagged with "data-translate-type" and "data-translate-id" which fills the parameters of this function.
 * @param {string} obj_type - The type of object being translated, allows separating different translation objects which may use the same id
 * @param {string} obj_id - The id of the specific object to be translated
 * @param {string} source_lang - The source language to translate from
 */
function toggle_translate(obj_type, obj_id, source_lang) {
    const parent_item = document.querySelector(`[data-translate-type="${obj_type}"][data-translate-id="${obj_id}"]`);
    const is_translated = parent_item.dataset.isTranslated == "true" ? true : false;
    // Find all translateable elements under the parent element 
    const promises = parent_item.querySelectorAll("[data-translate-me").forEach(async (translate_item) => {
        const original_text = translate_item.innerText;
        if (translate_item.nextSibling == null || !('translateTemp' in translate_item.nextElementSibling.dataset)) {
            // Translation has not yet occurred as temp element containing original text does not exist.
            const temp_element = document.createElement('span');
            temp_element.dataset.translateTemp = "true";
            temp_element.hidden = true;

            // Change content to loading gif then perform actual translation via AJAX and store to temp_element
            translate_item.innerHTML = `<img src="${loading_gif}">`;
            const response = await fetch('/translate', {
                method: 'POST',
                headers: {'Content-Type': 'application/json; charset=utf-8'},
                body: JSON.stringify({
                text: original_text,
                source_language: source_lang,
                dest_language: dest_lang
                })
            })
            const data = await response.json();
            temp_element.innerText = data.text;
            translate_item.after(temp_element);
            // At this point the client can still be considered untranslated as the loading gif is still playing, but the translated text is preloaded into the temp_element
        }
        // Find temp_element - should be the next sibling but keep checking just in case.
        let temp_element = translate_item.nextElementSibling;
        while (temp_element.dataset.translateTemp != "true") {
            if (temp_element == null) break;
            temp_element = temp_element.nextElementSibling;
        }
        if (temp_element) {
            translate_item.innerText = temp_element.innerText;
            temp_element.innerText = original_text;
        }
    });
    // Swap hidden status of all translate action buttons (Translate/Show Original)
    parent_item.querySelectorAll("[data-translate-action]").forEach((translate_button) => translate_button.hidden = !(translate_button.hidden));
}

/**
 * Performs translation on DOM elements with text not in the users current locale
 * This may involve multiple DOM elements per-object (eg. title & description) which are tagged with "data-translate-me"
 * The parent element for the specific object must be tagged with "data-translate" which triggers the adding of translate buttons.
 * The parent element must also be tagged with "data-translate-type" and "data-translate-id" which fills the parameters of this function.
 * @param {string} obj_type - The type of object being translated, allows separating different translation objects which may use the same id
 * @param {string} obj_id - The id of the specific object to be translated
 * @returns {Element} - The button to add to the DOM
 */
function create_translate_button(obj_type, obj_id, source_lang, translate=true) {
    translate_button = document.createElement('a');
    translate_button.classList.add('btn', 'btn-primary');
    translate_button.innerText = translate ? translate_button_text : untranslate_button_text;
    translate_button.dataset.translateAction = translate ? "translate" : "untranslate";
    translate_button.hidden = translate ? false : true;
    translate_button.addEventListener("click", function() {
        toggle_translate(obj_type, obj_id, source_lang);
    });
    return translate_button;
}