document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('form input[type="email"], form input[type="number"], form input[data-phone]').forEach(function (field) {
        const feedback = document.createElement('span');
        feedback.className = 'field-feedback';
        feedback.setAttribute('aria-live', 'polite');
        field.insertAdjacentElement('afterend', feedback);

        function validate() {
            let message = '';
            if (field.value && field.hasAttribute('data-phone')) {
                const digits = field.value.replace(/[^0-9]/g, '');
                if (!/^\+?[0-9 ()-]+$/.test(field.value.trim()) || digits.length < 7 || digits.length > 15) {
                    message = 'Enter 7 to 15 digits, with an optional leading +.';
                }
            } else if (field.value && !field.validity.valid) {
                message = field.validationMessage;
            }
            feedback.textContent = message;
        }
        field.addEventListener('input', validate);
        field.addEventListener('blur', validate);
    });
});
