document.addEventListener('DOMContentLoaded', function () {

    const tableBody = document.querySelector('#items-container');
    const addButton = document.querySelector('#add-item');
    const totalForms = document.querySelector('#id_items-TOTAL_FORMS');

    if (!tableBody || !addButton || !totalForms) {
        return;
    }

    function calculateTotal() {

        let grandTotal = 0;

        tableBody.querySelectorAll('.item-row').forEach(function (row) {

            const quantity = parseFloat(
                row.querySelector('[name$="-quantity"]')?.value
            ) || 0;

            const unitCost = parseFloat(
                row.querySelector('[name$="-unit_cost"]')?.value
            ) || 0;

            const deleted = row.querySelector('[name$="-DELETE"]')?.checked;

            const itemTotal = deleted ? 0 : quantity * unitCost;

            row.querySelector('.item-total').textContent = itemTotal.toFixed(2);

            grandTotal += itemTotal;

        });

        document.querySelector('#grand-total').textContent = grandTotal.toFixed(2);
    }

    addButton.addEventListener('click', function () {

        const formCount = parseInt(totalForms.value);

        const firstRow = tableBody.querySelector('.item-row');
        const newRow = firstRow.cloneNode(true);

        newRow.querySelectorAll('input, select, textarea').forEach(function (field) {

            if (field.name) {
                field.name = field.name.replace(/-\d+-/, `-${formCount}-`);
            }

            if (field.id) {
                field.id = field.id.replace(/-\d+-/, `-${formCount}-`);
            }

            if (field.type === 'checkbox') {
                field.checked = false;
            } else {
                field.value = '';
            }

        });

        newRow.querySelector('.item-total').textContent = '0.00';

        tableBody.appendChild(newRow);

        totalForms.value = formCount + 1;

    });

    tableBody.addEventListener('click', function (event) {

        const button = event.target.closest('.remove-item');

        if (!button) return;

        const row = button.closest('.item-row');
        const deleteField = row.querySelector('[name$="-DELETE"]');

        if (deleteField) {
            deleteField.checked = true;
            row.style.display = 'none';
        } else {
            row.remove();
        }

        calculateTotal();

    });

    tableBody.addEventListener('input', calculateTotal);
    tableBody.addEventListener('change', calculateTotal);

    calculateTotal();

});