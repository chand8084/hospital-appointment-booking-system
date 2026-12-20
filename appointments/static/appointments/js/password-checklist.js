document.addEventListener('DOMContentLoaded', function () {
    const password = document.querySelector('[name="password1"]');
    const confirmation = document.querySelector('[name="password2"]');
    if (!password || !confirmation) return;

    function updateChecklist() {
        const rules = {
            length: password.value.length >= 8,
            letter: /[a-zA-Z]/.test(password.value),
            number: /[0-9]/.test(password.value),
            match: password.value.length > 0 && password.value === confirmation.value
        };
        document.querySelectorAll('[data-rule]').forEach(function (item) {
            const satisfied = rules[item.dataset.rule];
            item.classList.toggle('is-satisfied', satisfied);
            item.setAttribute('aria-label', item.textContent.trim() + (satisfied ? ', satisfied' : ', pending'));
        });
    }

    password.addEventListener('input', updateChecklist);
    confirmation.addEventListener('input', updateChecklist);
    updateChecklist();
});
