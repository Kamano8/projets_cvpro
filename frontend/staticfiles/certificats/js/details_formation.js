/**
 * details_formation.js - Espace de Pilotage des Formations ValoraPro
 * Gestion interactive : Drag & drop, Modales, Aperçus, Recherche temps-réel, Toast Notifications
 */

// ─── Import Excel : drag & drop, sélection et envoi ───────────────────
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fichier-excel-input');
const fileBadge = document.getElementById('file-selected-badge');
const fileNameDisplay = document.getElementById('selected-file-name');
const removeFileBtn = document.getElementById('btn-retirer-fichier');

function updateFilePreview() {
    if (fileInput && fileInput.files && fileInput.files[0]) {
        const file = fileInput.files[0];
        fileNameDisplay.textContent = file.name + ' (' + (file.size / 1024).toFixed(1) + ' KB)';
        fileBadge.style.display = 'flex';
        dropzone.style.display = 'none';
    }
}

function retirerFichierSelectionne() {
    if (!fileInput) return;
    fileInput.value = '';
    if (fileBadge) fileBadge.style.display = 'none';
    if (dropzone) dropzone.style.display = 'block';
}

if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => fileInput.click());

    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add('drag-over');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove('drag-over');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length) {
            fileInput.files = files;
            updateFilePreview();
        }
    });

    fileInput.addEventListener('change', updateFilePreview);
}

if (removeFileBtn) {
    removeFileBtn.addEventListener('click', retirerFichierSelectionne);
}

const importForm = document.getElementById('form-import');
if (importForm) {
    importForm.addEventListener('submit', function (e) {
        e.preventDefault();
        const btn = document.getElementById('btn-generer');

        if (!fileInput.files || !fileInput.files[0]) {
            afficherToast('warning', 'Sélectionnez un fichier Excel (.xlsx) avant de lancer la génération.');
            return;
        }

        btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Génération en cours...';
        btn.disabled = true;

        fetch(this.action, { method: 'POST', body: new FormData(this) })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    afficherToast('success', `${data.count} certificat(s) généré(s) avec succès !`);
                    setTimeout(() => window.location.reload(), 1200);
                } else {
                    afficherToast('error', 'Erreur : ' + (data.error || 'Une erreur est survenue lors de la génération.'));
                    btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Importer et Générer les Certificats';
                    btn.disabled = false;
                }
            })
            .catch(err => {
                console.error(err);
                afficherToast('error', 'Une erreur de communication est survenue. Vérifiez votre connexion.');
                btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Importer et Générer les Certificats';
                btn.disabled = false;
            });
    });
}

// ─── Filtrage en temps réel des participants ──────────────────────────
const searchInput = document.getElementById('search-etudiant');
if (searchInput) {
    searchInput.addEventListener('input', filtrerCertificats);
}

function filtrerCertificats() {
    const q = (searchInput.value || '').trim().toLowerCase();
    const rows = document.querySelectorAll('.diplome-row');
    let visibleCount = 0;

    rows.forEach(row => {
        const text = row.getAttribute('data-search') || '';
        if (!q || text.includes(q)) {
            row.style.display = '';
            visibleCount++;
        } else {
            row.style.display = 'none';
        }
    });

    const countEl = document.getElementById('filtered-count');
    if (countEl) countEl.textContent = visibleCount;
}

// ─── Système de Toast Notifications ───────────────────────────────────
function afficherToast(type, message) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icons = {
        success: 'fa-circle-check',
        error: 'fa-circle-xmark',
        warning: 'fa-triangle-exclamation',
        info: 'fa-circle-info'
    };
    const colors = {
        success: { bg: '#DCFCE7', border: '#86EFAC', color: '#166534', icon: '#16A34A' },
        error:   { bg: '#FEE2E2', border: '#FCA5A5', color: '#991B1B', icon: '#DC2626' },
        warning: { bg: '#FEF3C7', border: '#FDE68A', color: '#92400E', icon: '#D97706' },
        info:    { bg: '#EEF2FF', border: '#C7D2FE', color: '#3730A3', icon: '#4F46E5' }
    };

    const c = colors[type] || colors.info;
    const toast = document.createElement('div');
    toast.style.cssText = `
        display: flex; align-items: center; gap: 12px;
        padding: 14px 18px; border-radius: 12px;
        background: ${c.bg}; border: 1px solid ${c.border}; color: ${c.color};
        font-size: 0.875rem; font-weight: 600; max-width: 380px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.12);
        animation: toastIn 0.3s cubic-bezier(0.16, 1, 0.3, 1);
        pointer-events: auto;
    `;
    toast.innerHTML = `
        <i class="fa-solid ${icons[type] || icons.info}" style="font-size:1.1rem;color:${c.icon};flex-shrink:0;"></i>
        <span style="flex:1;">${message}</span>
        <button onclick="this.parentElement.remove()" style="background:none;border:none;cursor:pointer;color:${c.color};opacity:0.6;font-size:1.1rem;line-height:1;padding:0;margin-left:4px;">×</button>
    `;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.animation = 'toastOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, 4500);
}

// Ajouter keyframes dynamiquement
if (!document.getElementById('toast-styles')) {
    const style = document.createElement('style');
    style.id = 'toast-styles';
    style.textContent = `
        @keyframes toastIn { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
        @keyframes toastOut { from { transform: translateX(0); opacity: 1; } to { transform: translateX(100%); opacity: 0; } }
        @keyframes fadeInOverlay { from { opacity: 0; } to { opacity: 1; } }
        @keyframes scaleUpModal { from { transform: scale(0.96) translateY(20px); opacity: 0; } to { transform: scale(1) translateY(0); opacity: 1; } }
    `;
    document.head.appendChild(style);
}

// ─── Visionneuse PDF Diplôme ──────────────────────────────────────────
document.querySelectorAll('.js-view-pdf').forEach(btn => {
    btn.addEventListener('click', () => {
        ouvrirCertificat(btn.dataset.pdfUrl, btn.dataset.pdfNom);
    });
});

function ouvrirCertificat(url, nom) {
    const iframe = document.getElementById('pdf-modal-iframe');
    const title = document.getElementById('pdf-modal-nom');
    const dlBtn = document.getElementById('pdf-modal-dl-btn');
    const modal = document.getElementById('pdf-modal-overlay');

    if (iframe) iframe.src = url;
    if (title) title.textContent = 'Certificat – ' + nom;
    if (dlBtn) dlBtn.href = url;
    if (modal) modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function fermerCertificat(event) {
    if (event && event.target !== document.getElementById('pdf-modal-overlay')) return;
    const modal = document.getElementById('pdf-modal-overlay');
    if (modal) modal.classList.remove('active');
    const iframe = document.getElementById('pdf-modal-iframe');
    if (iframe) iframe.src = '';
    document.body.style.overflow = '';
}

const pdfModalOverlay = document.getElementById('pdf-modal-overlay');
const pdfModalClose = document.getElementById('pdf-modal-close');

if (pdfModalOverlay) {
    pdfModalOverlay.addEventListener('click', fermerCertificat);
}
if (pdfModalClose) {
    pdfModalClose.addEventListener('click', () => {
        const modal = document.getElementById('pdf-modal-overlay');
        if (modal) modal.classList.remove('active');
        const iframe = document.getElementById('pdf-modal-iframe');
        if (iframe) iframe.src = '';
        document.body.style.overflow = '';
    });
}

// ─── Modale Aperçu Rapide Modèle ──────────────────────────────────────
function ouvrirApercuModele(url) {
    const modal = document.getElementById('preview-modele-modal');
    const iframe = document.getElementById('preview-modele-iframe');
    if (modal && iframe) {
        iframe.src = url;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function fermerApercuModele() {
    const modal = document.getElementById('preview-modele-modal');
    const iframe = document.getElementById('preview-modele-iframe');
    if (modal) modal.classList.remove('active');
    if (iframe) iframe.src = '';
    document.body.style.overflow = '';
}

// ─── Modale Ajouter un Participant ────────────────────────────────────
function ouvrirModalAjouterParticipant() {
    const modal = document.getElementById('modal-ajouter-participant');
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
        setTimeout(() => {
            const input = document.getElementById('add-prenom');
            if (input) input.focus();
        }, 100);
    }
}

function fermerModalAjouterParticipant(event) {
    if (event && event.target !== document.getElementById('modal-ajouter-participant')) return;
    const modal = document.getElementById('modal-ajouter-participant');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Modifier un Participant ───────────────────────────────────
function ouvrirModalModifierParticipant(targetUrlOrId, prenom, nom, email, focusEmail = false) {
    const modal = document.getElementById('modal-modifier-participant');
    const form = document.getElementById('form-modifier-participant');
    const inputPrenom = document.getElementById('edit-prenom');
    const inputNom = document.getElementById('edit-nom');
    const inputEmail = document.getElementById('edit-email');

    if (modal && form) {
        const targetStr = String(targetUrlOrId);
        if (targetStr.startsWith('/') || targetStr.startsWith('http')) {
            form.action = targetStr;
        } else {
            form.action = window.location.pathname.replace(/\/$/, '').replace(/\/dashboard$/, '') + '/modifier/' + targetStr + '/';
        }

        if (inputPrenom) inputPrenom.value = prenom || '';
        if (inputNom) inputNom.value = nom || '';
        if (inputEmail) inputEmail.value = email || '';

        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
        setTimeout(() => {
            if (focusEmail && inputEmail) {
                inputEmail.focus();
                inputEmail.select();
            } else if (inputPrenom) {
                inputPrenom.focus();
            }
        }, 120);
    }
}

function fermerModalModifierParticipant(event) {
    if (event && event.target !== document.getElementById('modal-modifier-participant')) return;
    const modal = document.getElementById('modal-modifier-participant');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Modifier Formation ────────────────────────────────────────
function ouvrirModalModifierFormation() {
    const modal = document.getElementById('modal-modifier-formation');
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
        setTimeout(() => {
            const input = document.getElementById('formation-nom');
            if (input) input.focus();
        }, 100);
    }
}

function fermerModalModifierFormation(event) {
    if (event && event.target !== document.getElementById('modal-modifier-formation')) return;
    const modal = document.getElementById('modal-modifier-formation');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Modèle Email (Sujet & Corps) ──────────────────────────────
function ouvrirModalModeleEmail() {
    const modal = document.getElementById('modal-modele-email');
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
        setTimeout(() => {
            const input = document.getElementById('email-sujet');
            if (input) input.focus();
        }, 100);
    }
}

function fermerModalModeleEmail(event) {
    if (event && event.target !== document.getElementById('modal-modele-email')) return;
    const modal = document.getElementById('modal-modele-email');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

const formModeleEmail = document.getElementById('form-modele-email');
if (formModeleEmail) {
    formModeleEmail.addEventListener('submit', function (e) {
        e.preventDefault();
        const btn = document.getElementById('btn-save-modele-email');
        if (btn) btn.disabled = true;

        fetch(this.action, {
            method: 'POST',
            body: new FormData(this)
        })
        .then(r => r.json())
        .then(data => {
            if (btn) btn.disabled = false;
            if (data.success) {
                afficherToast('success', '✉️ Modèle d\'email enregistré avec succès !');
                fermerModalModeleEmail();
            } else {
                afficherToast('error', 'Erreur : ' + (data.error || 'Impossible d\'enregistrer'));
            }
        })
        .catch(err => {
            if (btn) btn.disabled = false;
            afficherToast('error', 'Erreur de connexion');
        });
    });
}

// ─── Modale Vider la liste ────────────────────────────────────────────
function ouvrirModalViderListe() {
    const modal = document.getElementById('modal-vider-liste');
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function fermerModalViderListe(event) {
    if (event && event.target !== document.getElementById('modal-vider-liste')) return;
    const modal = document.getElementById('modal-vider-liste');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Confirmation Suppression Individuelle ─────────────────────
function ouvrirModalConfirmSupprimer(actionUrl, nomComplet) {
    const modal = document.getElementById('modal-confirm-supprimer');
    const form = document.getElementById('form-confirm-supprimer');
    const nomEl = document.getElementById('confirm-supprimer-nom');

    if (modal && form) {
        form.action = actionUrl;
        if (nomEl) nomEl.textContent = `Supprimer définitivement le certificat de ${nomComplet} ?`;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function fermerModalConfirmSupprimer(event) {
    if (event && event.target !== document.getElementById('modal-confirm-supprimer')) return;
    const modal = document.getElementById('modal-confirm-supprimer');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Confirmation Régénération Individuelle ────────────────────
let _regenUrl = null;

function ouvrirModalConfirmRegen(actionUrl, nomComplet) {
    const modal = document.getElementById('modal-confirm-regen');
    const nomEl = document.getElementById('confirm-regen-nom');
    _regenUrl = actionUrl;

    if (modal) {
        if (nomEl) nomEl.textContent = `Régénérer le PDF de ${nomComplet} avec le design actuel ?`;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function lancerRegen() {
    if (_regenUrl) {
        window.location.href = _regenUrl;
    }
}

function fermerModalConfirmRegen(event) {
    if (event && event.target !== document.getElementById('modal-confirm-regen')) return;
    const modal = document.getElementById('modal-confirm-regen');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Confirmation Email Individuel ─────────────────────────────
function ouvrirModalConfirmEmail(actionUrl, nomComplet, emailDest) {
    const modal = document.getElementById('modal-confirm-email');
    const form = document.getElementById('form-confirm-email');
    const destEl = document.getElementById('confirm-email-destinataire');

    if (modal && form) {
        form.action = actionUrl;
        if (destEl) destEl.textContent = `Envoyer le certificat de ${nomComplet} à ${emailDest}`;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function fermerModalConfirmEmail(event) {
    if (event && event.target !== document.getElementById('modal-confirm-email')) return;
    const modal = document.getElementById('modal-confirm-email');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// Intercepter le submit email individuel pour donner un feedback de chargement
const formConfirmEmail = document.getElementById('form-confirm-email');
if (formConfirmEmail) {
    formConfirmEmail.addEventListener('submit', function () {
        const btn = document.getElementById('btn-envoyer-email-confirm');
        if (btn) {
            btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Envoi en cours...';
            btn.disabled = true;
        }
    });
}

// ─── Modale Confirmation Régénérer Tout ───────────────────────────────
function ouvrirModalConfirmRegenTout(actionUrl, nbCertificats) {
    const modal = document.getElementById('modal-confirm-regen-tout');
    const form = document.getElementById('form-confirm-regen-tout');
    const countEl = document.getElementById('confirm-regen-tout-count');

    if (modal && form) {
        form.action = actionUrl;
        if (countEl) countEl.textContent = `${nbCertificats} certificat(s) seront régénérés avec le modèle actuel.`;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function fermerModalConfirmRegenTout(event) {
    if (event && event.target !== document.getElementById('modal-confirm-regen-tout')) return;
    const modal = document.getElementById('modal-confirm-regen-tout');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Modale Confirmation Email en Masse ───────────────────────────────
function ouvrirModalConfirmEmailTout(actionUrl, nbCertificats) {
    const modal = document.getElementById('modal-confirm-email-tout');
    const form = document.getElementById('form-confirm-email-tout');
    const countEl = document.getElementById('confirm-email-tout-count');

    if (modal && form) {
        form.action = actionUrl;
        if (countEl) countEl.textContent = `Les certificats des ${nbCertificats} participant(s) non encore envoyés seront expédiés par email.`;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function fermerModalConfirmEmailTout(event) {
    if (event && event.target !== document.getElementById('modal-confirm-email-tout')) return;
    const modal = document.getElementById('modal-confirm-email-tout');
    if (modal) modal.classList.remove('active');
    document.body.style.overflow = '';
}

// ─── Copier le lien de vérification ───────────────────────────────────
function copierLienVerification(urlRelative, btnElement) {
    const urlAbsolue = window.location.origin + urlRelative;
    navigator.clipboard.writeText(urlAbsolue).then(() => {
        // Feedback visuel temporaire sur le bouton
        const iconOriginal = btnElement.innerHTML;
        btnElement.innerHTML = '<i class="fa-solid fa-check" style="color:#16A34A;"></i>';
        btnElement.style.background = '#DCFCE7';
        btnElement.style.borderColor = '#86EFAC';
        afficherToast('success', '🔗 Lien de vérification copié dans le presse-papier !');
        setTimeout(() => {
            btnElement.innerHTML = iconOriginal;
            btnElement.style.background = '';
            btnElement.style.borderColor = '';
        }, 2000);
    }).catch(() => {
        // Fallback pour les navigateurs sans clipboard API
        const textarea = document.createElement('textarea');
        textarea.value = urlAbsolue;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        afficherToast('success', '🔗 Lien copié !');
    });
}

// ─── Navigation fluide Stepper ────────────────────────────────────────
function scrollToStep(stepElementId) {
    const el = document.getElementById(stepElementId);
    if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

// ─── Touche Echap ferme toutes les modales ─────────────────────────────
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        fermerCertificat();
        fermerApercuModele();
        fermerModalAjouterParticipant();
        fermerModalModifierParticipant();
        fermerModalModifierFormation();
        fermerModalModeleEmail();
        fermerModalViderListe();
        fermerModalConfirmSupprimer();
        fermerModalConfirmRegen();
        fermerModalConfirmEmail();
        fermerModalConfirmRegenTout();
        fermerModalConfirmEmailTout();
        deselectionnerTout();
    }
});

// ─── Sélection Partielle ou Totale (Batch Actions) ────────────────────
const selectAllCheckbox = document.getElementById('select-all-diplomes');
const floatingBar = document.getElementById('selection-floating-bar');
const counterBadge = document.getElementById('selection-counter');
const inlineCounters = document.querySelectorAll('.sel-count-inline');
const formActionGroupee = document.getElementById('form-action-groupee');
const inputActionGroupee = document.getElementById('input-action-groupee');
const containerIds = document.getElementById('container-ids-selectionnes');

function getCheckboxes() {
    return document.querySelectorAll('.select-diplome-checkbox');
}

function getVisibleCheckboxes() {
    return Array.from(document.querySelectorAll('.diplome-row'))
        .filter(row => row.style.display !== 'none')
        .map(row => row.querySelector('.select-diplome-checkbox'))
        .filter(Boolean);
}

function updateSelectionState() {
    const all = getCheckboxes();
    const checked = Array.from(all).filter(cb => cb.checked);
    const count = checked.length;

    // Mise à jour surbrillance des lignes
    all.forEach(cb => {
        const row = cb.closest('tr');
        if (row) {
            if (cb.checked) {
                row.classList.add('selected-row');
            } else {
                row.classList.remove('selected-row');
            }
        }
    });

    // Mise à jour de la case 'select all'
    if (selectAllCheckbox) {
        const visible = getVisibleCheckboxes();
        if (visible.length === 0) {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = false;
        } else {
            const visibleChecked = visible.filter(cb => cb.checked).length;
            selectAllCheckbox.checked = (visibleChecked === visible.length);
            selectAllCheckbox.indeterminate = (visibleChecked > 0 && visibleChecked < visible.length);
        }
    }

    // Affichage ou masquage de la barre flottante
    if (floatingBar) {
        if (count > 0) {
            floatingBar.style.display = 'block';
            if (counterBadge) counterBadge.textContent = count;
            inlineCounters.forEach(el => el.textContent = count);
            // Ajouter un espace en bas pour que la barre ne chevauche pas le contenu
            requestAnimationFrame(() => {
                const barHeight = floatingBar.offsetHeight || 80;
                document.body.style.paddingBottom = (barHeight + 40) + 'px';
            });
        } else {
            floatingBar.style.display = 'none';
            document.body.style.paddingBottom = '';
        }
    }
}

if (selectAllCheckbox) {
    selectAllCheckbox.addEventListener('change', function () {
        const visible = getVisibleCheckboxes();
        visible.forEach(cb => {
            cb.checked = selectAllCheckbox.checked;
        });
        updateSelectionState();
    });
}

document.addEventListener('change', function (e) {
    if (e.target && e.target.classList.contains('select-diplome-checkbox')) {
        updateSelectionState();
    }
});

function deselectionnerTout() {
    getCheckboxes().forEach(cb => { cb.checked = false; });
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = false;
        selectAllCheckbox.indeterminate = false;
    }
    updateSelectionState();
}

function executerActionGroupee(action) {
    const checked = Array.from(getCheckboxes()).filter(cb => cb.checked);
    if (!checked.length) {
        afficherToast('warning', 'Veuillez sélectionner au moins un participant.');
        return;
    }

    if (action === 'supprimer') {
        if (!confirm(`Supprimer définitivement les certificats de ces ${checked.length} participants sélectionnés ?`)) {
            return;
        }
    } else if (action === 'envoyer_emails') {
        if (!confirm(`Envoyer le certificat par email aux ${checked.length} participants sélectionnés ?`)) {
            return;
        }
    } else if (action === 'regenerer') {
        if (!confirm(`Régénérer le fichier PDF pour les ${checked.length} participants sélectionnés ?`)) {
            return;
        }
    }

    if (!formActionGroupee || !inputActionGroupee || !containerIds) return;

    inputActionGroupee.value = action;
    containerIds.innerHTML = '';

    checked.forEach(cb => {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = 'diplome_ids';
        input.value = cb.value;
        containerIds.appendChild(input);
    });

    formActionGroupee.submit();
}
