document.addEventListener('DOMContentLoaded', function () {

    const addButton = document.getElementById('add-item');
    const container = document.getElementById('items-container');
    const template = document.getElementById('empty-form-template');
    const totalForms = document.getElementById('id_items-TOTAL_FORMS');

    if (!addButton || !container || !template || !totalForms) {
        return;
    }

    addButton.addEventListener('click', function () {

        const formIndex = parseInt(totalForms.value);

        const html = template.innerHTML.replace(
            /__prefix__/g,
            formIndex
        );

        container.insertAdjacentHTML('beforeend', html);

        totalForms.value = formIndex + 1;

    });

});