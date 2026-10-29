function switchFormationView(mode) {
    const container = document.getElementById('formations-container');
    const btnGrid = document.getElementById('btn-view-grid');
    const btnList = document.getElementById('btn-view-list');

    if (!container || !btnGrid || !btnList) return;

    if (mode === 'list') {
        container.classList.add('view-list');
        btnList.classList.add('active');
        btnGrid.classList.remove('active');
        localStorage.setItem('valora_formations_view_mode', 'list');
    } else {
        container.classList.remove('view-list');
        btnGrid.classList.add('active');
        btnList.classList.remove('active');
        localStorage.setItem('valora_formations_view_mode', 'grid');
    }
}

function toggleFormationDropdown(event, id) {
    event.stopPropagation();
    const target = document.getElementById(id);
    const all = document.querySelectorAll('.dropdown-menu-custom');

    all.forEach(el => {
        if (el !== target) {
            el.classList.remove('active');
            const card = el.closest('.formation-card');
            if (card) card.classList.remove('dropdown-open');
        }
    });

    if (target) {
        target.classList.toggle('active');
        const card = target.closest('.formation-card');
        if (card) {
            if (target.classList.contains('active')) {
                card.classList.add('dropdown-open');
            } else {
                card.classList.remove('dropdown-open');
            }
        }
    }
}

document.addEventListener('click', function (e) {
    if (!e.target.closest('.dropdown-actions-wrap')) {
        document.querySelectorAll('.dropdown-menu-custom').forEach(el => el.classList.remove('active'));
        document.querySelectorAll('.formation-card.dropdown-open').forEach(el => el.classList.remove('dropdown-open'));
    }
});

document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        document.querySelectorAll('.dropdown-menu-custom').forEach(el => el.classList.remove('active'));
        document.querySelectorAll('.formation-card.dropdown-open').forEach(el => el.classList.remove('dropdown-open'));
        closeDeleteModal();
    }
});

function openDeleteModal(deleteUrl, formationName) {
    const modal = document.getElementById('modal-delete-formation');
    const nameEl = document.getElementById('delete-modal-formation-name');
    const form = document.getElementById('form-delete-formation');

    if (modal && nameEl && form) {
        nameEl.textContent = `« ${formationName} »`;
        form.action = deleteUrl;
        modal.style.display = 'flex';
    }
}

function closeDeleteModal(event) {
    if (event && event.target && event.target !== document.getElementById('modal-delete-formation')) {
        return;
    }
    const modal = document.getElementById('modal-delete-formation');
    if (modal) modal.style.display = 'none';
}

document.addEventListener('DOMContentLoaded', function () {
    const savedMode = localStorage.getItem('valora_formations_view_mode') || 'grid';
    switchFormationView(savedMode);

    document.querySelectorAll('.formation-card[data-href]').forEach(card => {
        card.addEventListener('click', function (event) {
            if (event.target.closest('a, button, form, input, select, textarea')) {
                return;
            }
            window.location.href = card.dataset.href;
        });

        card.addEventListener('keydown', function (event) {
            if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                window.location.href = card.dataset.href;
            }
        });
    });

    const searchInput = document.getElementById('search-formation');
    if (searchInput) {
        searchInput.addEventListener('input', function () {
            const q = (this.value || '').trim().toLowerCase();
            document.querySelectorAll('.formation-card[data-href]').forEach(card => {
                const title = (card.querySelector('h3')?.textContent || '').toLowerCase();
                const session = (card.querySelector('.formation-session-date')?.textContent || '').toLowerCase();
                if (!q || title.includes(q) || session.includes(q)) {
                    card.style.display = '';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }
});
