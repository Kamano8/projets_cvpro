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

// ─── Configuration des actions groupées pour la modale custom ──────────
let pendingBatchAction = null;

const BATCH_ACTION_CONFIG = {
    envoyer_emails: {
        iconClass: 'fa-solid fa-paper-plane',
        iconStyle: 'background:#EEF2FF;color:#4F46E5;',
        title: 'Envoyer les certificats par email ?',
        subtitle: (n) => `${n} participant${n > 1 ? 's' : ''} recevront leur certificat par email.`,
        infoBoxStyle: 'background:#EEF2FF;border-color:#C7D2FE;color:#4338CA;',
        infoIconStyle: 'color:#4F46E5;',
        infoIcon: 'fa-solid fa-envelope',
        infoText: (n) => `Un email individuel avec le certificat PDF en pièce jointe sera envoyé à chaque participant sélectionné. Les certificats déjà envoyés ne seront pas renvoyés.`,
        confirmBtnStyle: 'background:linear-gradient(135deg,#4F46E5,#6366F1);box-shadow:0 4px 14px rgba(79,70,229,0.35);',
        confirmIcon: 'fa-solid fa-paper-plane',
        confirmText: (n) => `Envoyer ${n} email${n > 1 ? 's' : ''}`,
    },
    regenerer: {
        iconClass: 'fa-solid fa-arrows-rotate',
        iconStyle: 'background:#FEF3C7;color:#D97706;',
        title: 'Régénérer les certificats PDF ?',
        subtitle: (n) => `${n} certificat${n > 1 ? 's' : ''} seront régénéré${n > 1 ? 's' : ''} avec le design actuel.`,
        infoBoxStyle: 'background:#FFFBEB;border-color:#FDE68A;color:#92400E;',
        infoIconStyle: 'color:#D97706;',
        infoIcon: 'fa-solid fa-circle-info',
        infoText: (n) => `Les anciens fichiers PDF seront remplacés par de nouvelles versions générées avec le modèle et les personnalisations actuels. Cette opération peut prendre quelques secondes.`,
        confirmBtnStyle: 'background:linear-gradient(135deg,#F59E0B,#D97706);box-shadow:0 4px 14px rgba(245,158,11,0.35);',
        confirmIcon: 'fa-solid fa-arrows-rotate',
        confirmText: (n) => `Régénérer ${n} PDF`,
    },
    supprimer: {
        iconClass: 'fa-solid fa-trash-can',
        iconStyle: 'background:#FEE2E2;color:#DC2626;',
        title: 'Supprimer les participants sélectionnés ?',
        subtitle: (n) => `${n} participant${n > 1 ? 's' : ''} et leur${n > 1 ? 's' : ''} certificat${n > 1 ? 's' : ''} seront supprimé${n > 1 ? 's' : ''}.`,
        infoBoxStyle: 'background:#FEF2F2;border-color:#FECACA;color:#991B1B;',
        infoIconStyle: 'color:#DC2626;',
        infoIcon: 'fa-solid fa-triangle-exclamation',
        infoText: (n) => `Les fichiers PDF associés seront également supprimés. Cette action est irréversible et ne peut pas être annulée.`,
        confirmBtnStyle: 'background:linear-gradient(135deg,#EF4444,#DC2626);box-shadow:0 4px 14px rgba(220,38,38,0.35);',
        confirmIcon: 'fa-solid fa-trash',
        confirmText: (n) => `Supprimer ${n} certificat${n > 1 ? 's' : ''}`,
    },
    telecharger_zip: {
        iconClass: 'fa-solid fa-file-zipper',
        iconStyle: 'background:#ECFDF5;color:#059669;',
        title: 'Télécharger l\'archive ZIP ?',
        subtitle: (n) => `${n} certificat${n > 1 ? 's' : ''} seront regroupé${n > 1 ? 's' : ''} dans une archive ZIP.`,
        infoBoxStyle: 'background:#ECFDF5;border-color:#A7F3D0;color:#065F46;',
        infoIconStyle: 'color:#059669;',
        infoIcon: 'fa-solid fa-download',
        infoText: (n) => `Un fichier ZIP contenant les ${n} certificat${n > 1 ? 's' : ''} PDF sélectionné${n > 1 ? 's' : ''} sera téléchargé sur votre appareil.`,
        confirmBtnStyle: 'background:linear-gradient(135deg,#10B981,#059669);box-shadow:0 4px 14px rgba(5,150,105,0.35);',
        confirmIcon: 'fa-solid fa-file-zipper',
        confirmText: (n) => `Télécharger le ZIP`,
    }
};

function executerActionGroupee(action) {
    const checked = Array.from(getCheckboxes()).filter(cb => cb.checked);
    if (!checked.length) {
        afficherToast('warning', 'Veuillez sélectionner au moins un participant.');
        return;
    }

    const config = BATCH_ACTION_CONFIG[action];
    if (!config) return;

    const count = checked.length;
    pendingBatchAction = action;

    // Remplir dynamiquement la modale
    const modal = document.getElementById('modal-confirm-batch');
    const icon = document.getElementById('batch-modal-icon');
    const title = document.getElementById('batch-modal-title');
    const subtitle = document.getElementById('batch-modal-subtitle');
    const infoBox = document.getElementById('batch-modal-info-box');
    const infoIcon = document.getElementById('batch-modal-info-icon');
    const infoText = document.getElementById('batch-modal-info-text');
    const confirmBtn = document.getElementById('batch-modal-confirm-btn');
    const confirmIcon = document.getElementById('batch-modal-confirm-icon');
    const confirmText = document.getElementById('batch-modal-confirm-text');
    const participantsList = document.getElementById('batch-modal-participants-list');
    const namesContainer = document.getElementById('batch-modal-names-container');

    // Icône
    icon.innerHTML = `<i class="${config.iconClass}"></i>`;
    icon.setAttribute('style', config.iconStyle);

    // Textes
    title.textContent = config.title;
    subtitle.textContent = config.subtitle(count);

    // Info box
    infoBox.setAttribute('style', config.infoBoxStyle);
    infoIcon.className = config.infoIcon;
    infoIcon.setAttribute('style', config.infoIconStyle);
    infoText.textContent = config.infoText(count);

    // Bouton de confirmation
    confirmBtn.setAttribute('style', config.confirmBtnStyle);
    confirmIcon.className = config.confirmIcon;
    confirmText.textContent = config.confirmText(count);

    // Liste des participants sélectionnés (noms en pills)
    namesContainer.innerHTML = '';
    const names = checked.map(cb => cb.getAttribute('data-nom') || 'Participant').slice(0, 20);
    names.forEach(name => {
        const pill = document.createElement('span');
        pill.style.cssText = 'display:inline-flex;align-items:center;gap:4px;padding:3px 10px;background:var(--bg-surface);border:1px solid var(--border);border-radius:20px;font-size:0.78rem;font-weight:600;color:var(--text-primary);';
        pill.innerHTML = `<i class="fa-solid fa-user" style="font-size:0.65rem;opacity:0.5;"></i> ${name}`;
        namesContainer.appendChild(pill);
    });
    if (checked.length > 20) {
        const more = document.createElement('span');
        more.style.cssText = 'display:inline-flex;align-items:center;padding:3px 10px;background:var(--bg-surface);border:1px solid var(--border);border-radius:20px;font-size:0.78rem;font-weight:600;color:var(--text-secondary);';
        more.textContent = `+${checked.length - 20} autres`;
        namesContainer.appendChild(more);
    }
    participantsList.style.display = names.length > 0 ? 'block' : 'none';

    // Ouvrir la modale
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function fermerModalConfirmBatch(e) {
    if (e && e.target !== e.currentTarget) return;
    const modal = document.getElementById('modal-confirm-batch');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
    pendingBatchAction = null;
}

function confirmerActionGroupee() {
    if (!pendingBatchAction) return;

    const checked = Array.from(getCheckboxes()).filter(cb => cb.checked);
    if (!checked.length) return;

    // Si l'action est l'envoi d'emails : lancer la barre d'évolution en direct au lieu du rechargement
    if (pendingBatchAction === 'envoyer_emails') {
        fermerModalConfirmBatch();
        const participants = checked.map(cb => ({
            id: cb.value,
            nom: cb.getAttribute('data-nom') || 'Participant',
            email: cb.getAttribute('data-email') || '',
            envoye: cb.getAttribute('data-envoye') === '1'
        }));
        lancerProgressionEnvoiEmails(participants);
        return;
    }

    if (!formActionGroupee || !inputActionGroupee || !containerIds) return;

    inputActionGroupee.value = pendingBatchAction;
    containerIds.innerHTML = '';

    checked.forEach(cb => {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = 'diplome_ids';
        input.value = cb.value;
        containerIds.appendChild(input);
    });

    // Fermer la modale et soumettre
    fermerModalConfirmBatch();
    formActionGroupee.submit();
}

// Intercepter la soumission de l'envoi en masse pour afficher la barre d'évolution
const formConfirmEmailTout = document.getElementById('form-confirm-email-tout');
if (formConfirmEmailTout) {
    formConfirmEmailTout.addEventListener('submit', function (e) {
        e.preventDefault();
        fermerModalConfirmEmailTout();

        const allCheckboxes = Array.from(getCheckboxes());
        if (!allCheckboxes.length) {
            afficherToast('warning', 'Aucun participant dans cette formation.');
            return;
        }

        // Prendre en priorité ceux non encore envoyés, sinon tous
        let eligible = allCheckboxes.filter(cb => cb.getAttribute('data-envoye') !== '1');
        if (eligible.length === 0) {
            eligible = allCheckboxes;
        }

        const participants = eligible.map(cb => ({
            id: cb.value,
            nom: cb.getAttribute('data-nom') || 'Participant',
            email: cb.getAttribute('data-email') || '',
            envoye: cb.getAttribute('data-envoye') === '1'
        }));

        lancerProgressionEnvoiEmails(participants);
    });
}

// ══════════════════════════════════════════════════════════════════════════════
//  SYSTÈME DE PROGRESSION EN DIRECT - ENVOI DES EMAILS (BARRE D'ÉVOLUTION)
// ══════════════════════════════════════════════════════════════════════════════

let progressQueue = [];
let progressSuccess = [];
let progressErrors = [];
let progressIsCancelled = false;
let progressCurrentIndex = 0;
let progressIsRunning = false;

function lancerProgressionEnvoiEmails(participants) {
    if (!participants || participants.length === 0) {
        afficherToast('warning', 'Aucun participant sélectionné pour l\'envoi.');
        return;
    }

    progressQueue = [...participants];
    progressSuccess = [];
    progressErrors = [];
    progressIsCancelled = false;
    progressCurrentIndex = 0;
    progressIsRunning = true;

    const modal = document.getElementById('modal-progress-email');
    if (!modal) return;

    // Réinitialiser les éléments de l'interface
    const headerIcon = document.getElementById('progress-header-icon');
    const headerI = document.getElementById('progress-icon-i');
    const titleEl = document.getElementById('progress-modal-title');
    const subEl = document.getElementById('progress-modal-subtitle');
    const liveBadge = document.getElementById('progress-live-badge');
    const barFill = document.getElementById('progress-bar-fill');
    const barPercent = document.getElementById('progress-bar-percent');
    const barLabel = document.getElementById('progress-bar-label');
    const counterCurrent = document.getElementById('progress-counter-current');
    const counterTotal = document.getElementById('progress-counter-total');
    const counterSuccess = document.getElementById('progress-counter-success');
    const counterErrors = document.getElementById('progress-counter-errors');
    const listCount = document.getElementById('progress-list-count');
    const listSummary = document.getElementById('progress-list-summary');
    const itemsContainer = document.getElementById('progress-items-container');
    const btnCancel = document.getElementById('btn-cancel-progress-envoi');
    const btnFinish = document.getElementById('btn-finish-progress-envoi');
    const btnRetry = document.getElementById('btn-retry-failed-progress');
    const btnClose = document.getElementById('btn-close-progress-modal');

    // Réinitialisation des styles et textes
    if (headerIcon) {
        headerIcon.style.background = 'linear-gradient(135deg, #EEF2FF, #E0E7FF)';
        headerIcon.style.color = '#4F46E5';
    }
    if (headerI) headerI.className = 'fa-solid fa-paper-plane';
    if (titleEl) titleEl.textContent = 'Envoi des Certificats par Email';
    if (subEl) subEl.textContent = `Expédition en direct de ${participants.length} certificat(s)...`;
    if (liveBadge) {
        liveBadge.style.display = 'inline-flex';
        liveBadge.innerHTML = '<span class="live-pulse-dot"></span> EN COURS';
        liveBadge.style.background = '#EEF2FF';
        liveBadge.style.borderColor = '#C7D2FE';
        liveBadge.style.color = '#4F46E5';
    }

    if (counterCurrent) counterCurrent.textContent = '0';
    if (counterTotal) counterTotal.textContent = participants.length;
    if (counterSuccess) counterSuccess.textContent = '0';
    if (counterErrors) counterErrors.textContent = '0';
    if (listCount) listCount.textContent = participants.length;
    if (listSummary) listSummary.textContent = 'Flux en direct';

    if (barFill) barFill.style.width = '0%';
    if (barPercent) barPercent.textContent = '0%';
    if (barLabel) barLabel.textContent = 'Démarrage de la session d\'envoi...';

    if (btnCancel) btnCancel.style.display = 'inline-flex';
    if (btnFinish) btnFinish.style.display = 'none';
    if (btnRetry) btnRetry.style.display = 'none';
    if (btnClose) btnClose.style.display = 'none';

    // Remplir le conteneur des participants
    if (itemsContainer) {
        itemsContainer.innerHTML = '';
        participants.forEach(p => {
            const row = document.createElement('div');
            row.id = `progress-item-${p.id}`;
            row.className = 'progress-item-row';

            const initials = p.nom.split(' ').map(n => n[0]).filter(Boolean).slice(0, 2).join('').toUpperCase() || 'P';

            row.innerHTML = `
                <div style="display:flex;align-items:center;gap:10px;min-width:0;flex:1;">
                    <div style="width:32px;height:32px;border-radius:50%;background:var(--bg-surface);border:1px solid var(--border);color:var(--text-primary);font-size:0.75rem;font-weight:700;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
                        ${initials}
                    </div>
                    <div style="min-width:0;flex:1;">
                        <div style="font-size:0.83rem;font-weight:700;color:var(--text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                            ${p.nom}
                        </div>
                        <div style="font-size:0.74rem;color:var(--text-secondary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                            ${p.email || '(email non renseigné)'}
                        </div>
                        <div id="progress-err-msg-${p.id}" style="display:none;font-size:0.72rem;color:#DC2626;margin-top:3px;font-weight:600;"></div>
                    </div>
                </div>
                <div id="progress-status-badge-${p.id}">
                    <span class="progress-status-pill pending">
                        <i class="fa-regular fa-clock"></i> En attente
                    </span>
                </div>
            `;
            itemsContainer.appendChild(row);
        });
    }

    // Ouvrir la modale
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';

    // Démarrer l'envoi séquentiel
    traiterProchainEmail();
}

async function traiterProchainEmail() {
    if (progressIsCancelled) {
        finaliserProgressionEnvoi(true);
        return;
    }

    if (progressCurrentIndex >= progressQueue.length) {
        finaliserProgressionEnvoi(false);
        return;
    }

    const currentItem = progressQueue[progressCurrentIndex];
    const total = progressQueue.length;

    // Mise à jour de la boîte "Focus / En cours"
    const focusName = document.getElementById('progress-current-name');
    const focusEmail = document.getElementById('progress-current-email');
    const focusAvatar = document.getElementById('progress-current-avatar');
    const focusStatusText = document.getElementById('progress-current-status-text');
    const barLabel = document.getElementById('progress-bar-label');

    const initials = currentItem.nom.split(' ').map(n => n[0]).filter(Boolean).slice(0, 2).join('').toUpperCase() || 'P';
    if (focusAvatar) focusAvatar.textContent = initials;
    if (focusName) focusName.textContent = currentItem.nom;
    if (focusEmail) focusEmail.textContent = currentItem.email;
    if (focusStatusText) focusStatusText.textContent = `Envoi (${progressCurrentIndex + 1}/${total})...`;
    if (barLabel) barLabel.textContent = `Envoi en cours à ${currentItem.nom}...`;

    // Mise à jour visuelle de la ligne dans la liste
    const row = document.getElementById(`progress-item-${currentItem.id}`);
    const badgeContainer = document.getElementById(`progress-status-badge-${currentItem.id}`);
    if (row) {
        row.className = 'progress-item-row is-sending';
        row.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
    if (badgeContainer) {
        badgeContainer.innerHTML = `
            <span class="progress-status-pill sending">
                <i class="fa-solid fa-spinner fa-spin"></i> Envoi...
            </span>
        `;
    }

    // Appel AJAX vers le serveur pour envoyer le diplôme individuel
    let success = false;
    let errorMessage = '';

    try {
        const formationId = typeof FORMATION_ID !== 'undefined' ? FORMATION_ID : window.location.pathname.split('/').filter(Boolean)[1];
        const csrf = typeof CSRF_TOKEN !== 'undefined' ? CSRF_TOKEN : (document.querySelector('[name=csrfmiddlewaretoken]')?.value || '');

        const response = await fetch(`/certificats/${formationId}/envoyer-un-email/${currentItem.id}/`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': csrf,
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: 'format=json'
        });

        const data = await response.json().catch(() => ({ success: response.ok }));

        if (response.ok && data.success !== false) {
            success = true;
        } else {
            success = false;
            errorMessage = data.error || data.message || `Erreur serveur (${response.status})`;
        }
    } catch (err) {
        success = false;
        errorMessage = err.message || 'Erreur réseau ou déconnexion';
    }

    // Traitement du résultat
    if (success) {
        progressSuccess.push(currentItem);
        if (row) row.className = 'progress-item-row is-success';
        if (badgeContainer) {
            badgeContainer.innerHTML = `
                <span class="progress-status-pill success">
                    <i class="fa-solid fa-circle-check"></i> Envoyé
                </span>
            `;
        }

        // Mettre à jour la ligne dans la table principale (arrière-plan)
        mettreAJourLigneTablePrincipale(currentItem.id, true, '');
    } else {
        progressErrors.push({ ...currentItem, error: errorMessage });
        if (row) row.className = 'progress-item-row is-error';
        if (badgeContainer) {
            badgeContainer.innerHTML = `
                <span class="progress-status-pill error" title="${errorMessage}">
                    <i class="fa-solid fa-circle-xmark"></i> Échoué
                </span>
            `;
        }
        const errMsgEl = document.getElementById(`progress-err-msg-${currentItem.id}`);
        if (errMsgEl) {
            errMsgEl.textContent = `⚠️ ${errorMessage}`;
            errMsgEl.style.display = 'block';
        }

        // Mettre à jour la ligne dans la table principale (arrière-plan)
        mettreAJourLigneTablePrincipale(currentItem.id, false, errorMessage);
    }

    // Mise à jour des compteurs & barre de progression
    progressCurrentIndex++;
    const counterCurrentEl = document.getElementById('progress-counter-current');
    const counterSuccessEl = document.getElementById('progress-counter-success');
    const counterErrorsEl = document.getElementById('progress-counter-errors');

    if (counterCurrentEl) counterCurrentEl.textContent = progressCurrentIndex;
    if (counterSuccessEl) counterSuccessEl.textContent = progressSuccess.length;
    if (counterErrorsEl) counterErrorsEl.textContent = progressErrors.length;

    const percent = Math.round((progressCurrentIndex / total) * 100);
    const barFill = document.getElementById('progress-bar-fill');
    const barPercent = document.getElementById('progress-bar-percent');
    if (barFill) barFill.style.width = percent + '%';
    if (barPercent) barPercent.textContent = percent + '%';

    // Pause de 200ms pour fluidité visuelle
    setTimeout(traiterProchainEmail, 200);
}

function finaliserProgressionEnvoi(estInterrompu) {
    progressIsRunning = false;
    const headerIcon = document.getElementById('progress-header-icon');
    const headerI = document.getElementById('progress-icon-i');
    const titleEl = document.getElementById('progress-modal-title');
    const subEl = document.getElementById('progress-modal-subtitle');
    const liveBadge = document.getElementById('progress-live-badge');
    const barLabel = document.getElementById('progress-bar-label');
    const btnCancel = document.getElementById('btn-cancel-progress-envoi');
    const btnFinish = document.getElementById('btn-finish-progress-envoi');
    const btnRetry = document.getElementById('btn-retry-failed-progress');
    const btnClose = document.getElementById('btn-close-progress-modal');
    const retryCount = document.getElementById('btn-retry-count');

    if (btnCancel) btnCancel.style.display = 'none';
    if (btnFinish) btnFinish.style.display = 'inline-flex';
    if (btnClose) btnClose.style.display = 'flex';

    if (estInterrompu) {
        if (headerIcon) {
            headerIcon.style.background = '#FEF3C7';
            headerIcon.style.color = '#D97706';
        }
        if (headerI) headerI.className = 'fa-solid fa-pause';
        if (titleEl) titleEl.textContent = 'Envoi interrompu';
        if (subEl) subEl.textContent = `${progressSuccess.length} envoyé(s), ${progressErrors.length} échec(s), processus arrêté.`;
        if (liveBadge) {
            liveBadge.innerHTML = '<i class="fa-solid fa-pause"></i> ARRÊTÉ';
            liveBadge.style.background = '#FEF3C7';
            liveBadge.style.color = '#B45309';
            liveBadge.style.borderColor = '#FDE68A';
        }
        if (barLabel) barLabel.textContent = 'Envoi arrêté par l\'utilisateur.';
    } else {
        const nbErrors = progressErrors.length;
        if (nbErrors === 0) {
            if (headerIcon) {
                headerIcon.style.background = '#DCFCE7';
                headerIcon.style.color = '#15803D';
            }
            if (headerI) headerI.className = 'fa-solid fa-circle-check';
            if (titleEl) titleEl.textContent = 'Tous les certificats ont été envoyés !';
            if (subEl) subEl.textContent = `Félicitations, ${progressSuccess.length} email(s) ont été distribués avec succès.`;
            if (liveBadge) {
                liveBadge.innerHTML = '<i class="fa-solid fa-check"></i> TERMINÉ';
                liveBadge.style.background = '#DCFCE7';
                liveBadge.style.color = '#15803D';
                liveBadge.style.borderColor = '#86EFAC';
            }
            if (barLabel) barLabel.textContent = 'Envoi complété à 100%.';
            afficherToast('success', `🎉 Félicitations ! ${progressSuccess.length} certificats ont été envoyés avec succès.`);
        } else {
            if (headerIcon) {
                headerIcon.style.background = '#FEE2E2';
                headerIcon.style.color = '#DC2626';
            }
            if (headerI) headerI.className = 'fa-solid fa-triangle-exclamation';
            if (titleEl) titleEl.textContent = 'Envoi terminé avec des erreurs';
            if (subEl) subEl.textContent = `${progressSuccess.length} réussi(s), mais ${nbErrors} échec(s) nécessitent votre attention.`;
            if (liveBadge) {
                liveBadge.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> ERREURS';
                liveBadge.style.background = '#FEE2E2';
                liveBadge.style.color = '#B91C1C';
                liveBadge.style.borderColor = '#FECACA';
            }
            if (barLabel) barLabel.textContent = `Terminé : ${progressSuccess.length} réussis, ${nbErrors} échecs.`;
            afficherToast('warning', `⚠️ Envoi terminé : ${progressSuccess.length} réussis, ${nbErrors} échecs.`);

            // Afficher le bouton de réessai
            if (btnRetry) {
                btnRetry.style.display = 'inline-flex';
                if (retryCount) retryCount.textContent = nbErrors;
            }
        }
    }

    // Boîte du focus en bas
    const focusName = document.getElementById('progress-current-name');
    const focusEmail = document.getElementById('progress-current-email');
    const focusStatusText = document.getElementById('progress-current-status-text');
    const focusAvatar = document.getElementById('progress-current-avatar');
    if (focusAvatar) focusAvatar.innerHTML = '<i class="fa-solid fa-flag-checkered"></i>';
    if (focusName) focusName.textContent = 'Session d\'envoi terminée';
    if (focusEmail) focusEmail.textContent = `Total traité : ${progressCurrentIndex} participant(s)`;
    if (focusStatusText) focusStatusText.textContent = 'Terminé';
}

function annulerProgressionEnvoi() {
    if (confirm('Voulez-vous vraiment interrompre l\'envoi des emails en cours ?')) {
        progressIsCancelled = true;
    }
}

function reessayerEchecsProgression() {
    if (progressErrors.length === 0) return;
    const aReessayer = [...progressErrors];
    lancerProgressionEnvoiEmails(aReessayer);
}

function terminerProgressionEnvoi() {
    fermerModalProgressEmail();
    deselectionnerTout();
}

function fermerModalProgressEmail(e) {
    if (e && e.target !== e.currentTarget && e.target.id !== 'btn-close-progress-modal') return;
    if (progressIsRunning) {
        if (!confirm('L\'envoi est toujours en cours. Fermer cette fenêtre arrêtera la distribution. Continuer ?')) {
            return;
        }
        progressIsCancelled = true;
    }
    const modal = document.getElementById('modal-progress-email');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

function mettreAJourLigneTablePrincipale(diplomeId, estEnvoye, erreur) {
    const row = document.querySelector(`tr.diplome-row[data-id="${diplomeId}"]`);
    if (!row) return;

    // Colonne statut (4ème colonne)
    const tdStatut = row.children[3];
    if (tdStatut) {
        if (estEnvoye) {
            tdStatut.innerHTML = `
                <span class="badge-status sent" title="Certificat délivré par email">
                    <i class="fa-solid fa-check"></i> Envoyé
                </span>
            `;
            // Mettre à jour la checkbox
            const cb = row.querySelector('.select-diplome-checkbox');
            if (cb) cb.setAttribute('data-envoye', '1');
            // Mettre à jour le bouton individuel
            const btnSend = row.querySelector('.row-action-btn.btn-send');
            if (btnSend) btnSend.setAttribute('data-sent', 'true');
        } else {
            tdStatut.innerHTML = `
                <span class="badge-status pending" title="En attente d'expédition">
                    <i class="fa-regular fa-clock"></i> En attente
                </span>
                <span class="badge-status error" title="${erreur}" style="margin-left: 4px;">
                    <i class="fa-solid fa-triangle-exclamation"></i> Erreur
                </span>
            `;
        }
    }
}
