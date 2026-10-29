// ═══════════════════════════════════════════════════════════════════
// VALORAPRO — ÉDITEUR DE CERTIFICAT (JS)
// Gestion des interactions, synchronisation temps réel & animations
// ═══════════════════════════════════════════════════════════════════

const editorPage = document.getElementById('editor-page');
const csrfMeta = document.querySelector('meta[name="csrf-token"]');
const csrfToken = csrfMeta ? csrfMeta.content : '';
const SAVE_URL = editorPage ? editorPage.dataset.saveUrl : '';
const GENERATE_URL = editorPage ? editorPage.dataset.generateUrl : '';
const DETAILS_URL = editorPage ? editorPage.dataset.detailsUrl : '';

// ===================== TABS & SLIDING INDICATOR =====================
function updateTabIndicator(activeBtn) {
    const indicator = document.getElementById('sidebar-tab-indicator');
    if (!indicator || !activeBtn) return;
    indicator.style.transform = `translateX(${activeBtn.offsetLeft}px)`;
    indicator.style.width = `${activeBtn.offsetWidth}px`;
}

function switchTab(btn, panelId) {
    document.querySelectorAll('.sidebar-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

    btn.classList.add('active');
    const panel = document.getElementById(panelId);
    if (panel) {
        panel.classList.add('active');
    }

    updateTabIndicator(btn);

    // Redimensionner le canvas si l'onglet Images/Médias est ouvert
    if (panelId === 'tab-images' && typeof resizeCanvas === 'function') {
        setTimeout(resizeCanvas, 50);
    }
}

function openImportPanel() {
    const importBtn = document.getElementById('tab-import-btn');
    if (importBtn) switchTab(importBtn, 'tab-import');
}

// Initialiser l'indicateur d'onglet dès le chargement
window.addEventListener('DOMContentLoaded', () => {
    const initialActiveTab = document.querySelector('.sidebar-tab.active');
    if (initialActiveTab) {
        updateTabIndicator(initialActiveTab);
    }
});
window.addEventListener('resize', () => {
    const activeTab = document.querySelector('.sidebar-tab.active');
    if (activeTab) updateTabIndicator(activeTab);
});

// ===================== PREVIEW SCALING & ZOOM =====================
let currentScale = 1;

function fitPreview() {
    const area = document.getElementById('preview-area');
    const canvas = document.getElementById('preview-canvas');
    if (!area || !canvas) return;

    const certW = 794;
    const certH = 561;
    const areaW = area.clientWidth - 80;
    const areaH = area.clientHeight - 120;
    const scaleX = areaW / certW;
    const scaleY = areaH / certH;
    currentScale = Math.min(scaleX, scaleY, 1);
    canvas.style.transform = `scale(${currentScale})`;
}

function zoomIn() {
    currentScale = Math.min(currentScale + 0.1, 1.5);
    const canvas = document.getElementById('preview-canvas');
    if (canvas) canvas.style.transform = `scale(${currentScale})`;
}

function zoomOut() {
    currentScale = Math.max(currentScale - 0.1, 0.3);
    const canvas = document.getElementById('preview-canvas');
    if (canvas) canvas.style.transform = `scale(${currentScale})`;
}

function zoomReset() {
    fitPreview();
}

window.addEventListener('resize', fitPreview);
window.addEventListener('DOMContentLoaded', fitPreview);

// ===================== FLOATING ZOOM BAR IDLE FADE =====================
const floatingBar = document.getElementById('preview-floating-bar');
const previewArea = document.getElementById('preview-area');
let idleTimer = null;

function resetFloatingBarIdle() {
    if (!floatingBar) return;
    floatingBar.classList.remove('is-idle');
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => {
        floatingBar.classList.add('is-idle');
    }, 3500);
}

if (previewArea) {
    previewArea.addEventListener('mousemove', resetFloatingBarIdle);
    previewArea.addEventListener('mouseenter', resetFloatingBarIdle);
    resetFloatingBarIdle();
}

// ===================== SKELETON DISMISSAL =====================
const previewFrame = document.getElementById('preview-frame');
const previewSkeleton = document.getElementById('preview-skeleton');

function dismissSkeleton() {
    if (previewSkeleton) {
        previewSkeleton.classList.add('is-loaded');
    }
}

if (previewFrame) {
    previewFrame.addEventListener('load', () => {
        setTimeout(dismissSkeleton, 150);
    });
}
// Sécurité en cas de chargement depuis cache
setTimeout(dismissSkeleton, 1500);

// ===================== LIVE PREVIEW SYNC & INTERACTION =====================
function sendLiveFieldUpdate(fieldName, value) {
    if (previewFrame && previewFrame.contentWindow) {
        previewFrame.contentWindow.postMessage({
            type: 'UPDATE_FIELD_TEXT',
            field: fieldName,
            value: value
        }, '*');
    }
}

// Écoute des clics sur les éléments du certificat dans l'iframe
window.addEventListener('message', (e) => {
    if (e.data && e.data.type === 'CERT_FIELD_CLICKED') {
        const fieldKey = e.data.field;
        focusSidebarField(fieldKey);
    }
});

function focusSidebarField(fieldKey) {
    // Si le champ est un style ou couleur
    let targetInput = document.querySelector(`[name="${fieldKey}"]`) || document.getElementById(fieldKey);

    // Cas particulier : si on a cliqué sur 'date_delivrance', 'formation_nom', etc.
    if (!targetInput) {
        const row = document.querySelector(`[data-field-id="${fieldKey}"]`);
        if (row) targetInput = row.querySelector('input, textarea, select');
    }

    if (targetInput) {
        const parentPanel = targetInput.closest('.tab-panel');
        if (parentPanel) {
            const panelId = parentPanel.id;
            const tabBtn = document.querySelector(`.sidebar-tab[onclick*="${panelId}"]`);
            if (tabBtn) switchTab(tabBtn, panelId);
        }

        const fieldRow = targetInput.closest('.field-row') || targetInput.closest('.form-group');
        if (fieldRow) {
            fieldRow.scrollIntoView({ behavior: 'smooth', block: 'center' });
            fieldRow.classList.add('is-highlighted');
            setTimeout(() => fieldRow.classList.remove('is-highlighted'), 1200);
        }

        targetInput.focus();
    }
}

// ===================== AUTO-SAVE & LIVE PREVIEW =====================
let saveTimer = null;
const savingBadge = document.getElementById('saving-badge');

function showSaving() {
    if (savingBadge) savingBadge.classList.add('show');
}
function hideSaving() {
    if (savingBadge) savingBadge.classList.remove('show');
}

function collectFormData() {
    const formData = new FormData();

    // Inputs classiques
    document.querySelectorAll('.auto-save').forEach(input => {
        if (input.type === 'radio' && !input.checked) return;
        if (input.type === 'checkbox') {
            formData.append(input.name, input.checked ? 'true' : 'false');
            return;
        }
        formData.append(input.name, input.value);
    });

    // Fichiers (Logo, Cachet, Fond, etc.)
    document.querySelectorAll('.auto-save-file').forEach(input => {
        if (input.files.length > 0) {
            formData.append(input.name, input.files[0]);
        }
    });

    return formData;
}

function triggerSave(immediateReload = false) {
    showSaving();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
        const formData = collectFormData();
        formData.append('csrfmiddlewaretoken', csrfToken);

        if (window.signatureBase64) {
            formData.append('signature_base64', window.signatureBase64);
        }

        fetch(SAVE_URL, { method: 'POST', body: formData })
            .then(r => r.json())
            .then(data => {
                if (data.success && immediateReload) {
                    refreshPreview();
                }
                hideSaving();
            })
            .catch(() => hideSaving());
    }, immediateReload ? 100 : 500);
}

function refreshPreview() {
    if (previewFrame) {
        previewFrame.src = previewFrame.src.split('?')[0] + '?t=' + Date.now();
    }
}

function syncReveal(checkbox) {
    const targetId = checkbox.dataset.reveal;
    if (!targetId) return;
    const body = document.getElementById(targetId);
    if (body) body.style.display = checkbox.checked ? 'block' : 'none';
}

function updateExcelHint() {
    const hint = document.getElementById('excel-colonnes-hint');
    if (!hint) return;
    const colonnes = ['<strong>Prénom</strong>*', '<strong>Nom</strong>*', '<strong>Email</strong>*'];
    if (document.querySelector('input[name="afficher_note"]')?.checked) colonnes.push('<strong>Note</strong>');
    if (document.querySelector('input[name="afficher_mention"]')?.checked) colonnes.push('<strong>Mention</strong>');
    if (document.querySelector('input[name="afficher_date_naissance"]')?.checked) colonnes.push('<strong>Date de naissance</strong>');
    hint.innerHTML = 'Colonnes du modèle : ' + colonnes.join(', ');
}

// Initialisation des synchronisations
document.querySelectorAll('input[data-reveal]').forEach(cb => {
    syncReveal(cb);
    cb.addEventListener('change', () => syncReveal(cb));
});

document.querySelectorAll('input[name="afficher_note"], input[name="afficher_mention"], input[name="afficher_date_naissance"]').forEach(cb => {
    cb.addEventListener('change', updateExcelHint);
});

// Écouteurs sur tous les champs de saisie pour live update instantané + auto-save
document.querySelectorAll('.auto-save, .auto-save-file').forEach(el => {
    const isChangeOnly = (el.type === 'radio' || el.type === 'color' || el.type === 'file' || el.type === 'checkbox' || el.tagName === 'SELECT');

    el.addEventListener('input', function() {
        if (!isChangeOnly) {
            // Live update instantané du texte dans le certificat
            const fieldName = this.name || this.id;
            sendLiveFieldUpdate(fieldName, this.value);
            triggerSave(false);
        }
    });

    el.addEventListener('change', function() {
        if (this.type === 'radio' && this.name === 'nom_modele_html') {
            document.querySelectorAll('.model-card').forEach(c => c.classList.remove('selected'));
            this.parentElement.classList.add('selected');
            // Recharger l'iframe pour changer de modèle
            triggerSave(true);
            return;
        }

        // Pour les couleurs, fichiers ou toggles : sauvegarder et rafraîchir
        triggerSave(true);
    });
});

// ===================== COLOR SYNC =====================
function syncColor(colorPicker, fieldName) {
    const textInput = document.querySelector(`input[name="${fieldName}"]`);
    if (textInput) {
        textInput.value = colorPicker.value;
    }
    triggerSave(true);
}

function syncColorText(textInput) {
    const wrap = textInput.closest('.color-input-wrap');
    if (!wrap) return;
    const colorPicker = wrap.querySelector('input[type="color"]');
    if (colorPicker && /^#[0-9a-fA-F]{6}$/.test(textInput.value)) {
        colorPicker.value = textInput.value;
        triggerSave(true);
    }
}

// ===================== IMPORT & GENERATION ANIMATION =====================
function updateFileLabel(input) {
    const label = document.getElementById('file-label');
    if (label && input.files[0]) {
        label.textContent = '📎 ' + input.files[0].name;
        label.style.display = 'block';
    }
}

function handleImportAndGenerate() {
    const fileInput = document.getElementById('excel-file');
    if (!fileInput || !fileInput.files[0]) {
        alert('Veuillez sélectionner un fichier Excel (.xlsx).');
        return;
    }
    const btn = document.getElementById('btn-generer');
    if (!btn) return;

    btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Génération en cours…';
    btn.disabled = true;

    let fd = new FormData();
    fd.append('fichier_excel', fileInput.files[0]);
    fd.append('csrfmiddlewaretoken', csrfToken);

    fetch(GENERATE_URL, { method: 'POST', body: fd })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                // Animation de succès : coche animée puis redirection
                btn.classList.add('is-success');
                btn.innerHTML = '<i class="fa-solid fa-check"></i> Certificats générés !';
                setTimeout(() => {
                    window.location.href = DETAILS_URL;
                }, 800);
            } else {
                alert('Erreur : ' + (data.error || 'Impossible de générer'));
                btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Générer';
                btn.disabled = false;
            }
        })
        .catch(() => {
            alert("Une erreur s'est produite lors de la génération.");
            btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Générer';
            btn.disabled = false;
        });
}

// ===================== AI ASSISTANT =====================
function openAIAssistant(field) {
    alert("✨ Assistant IA — Champ : " + field + "\n\nCette fonctionnalité arrive prochainement !");
}

// ===================== SIGNATURE PAD =====================
const canvas = document.getElementById('signature-pad');
if (canvas) {
    const ctx = canvas.getContext('2d');
    let isDrawing = false;

    window.resizeCanvas = function() {
        const ratio = Math.max(window.devicePixelRatio || 1, 1);
        canvas.width = canvas.offsetWidth * ratio;
        canvas.height = canvas.offsetHeight * ratio;
        ctx.scale(ratio, ratio);
        ctx.strokeStyle = '#000000';
        ctx.lineWidth = 2;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
    };

    window.addEventListener("resize", resizeCanvas);

    function getCoordinates(event) {
        const rect = canvas.getBoundingClientRect();
        if (event.touches && event.touches.length > 0) {
            return {
                x: event.touches[0].clientX - rect.left,
                y: event.touches[0].clientY - rect.top
            };
        }
        return {
            x: event.clientX - rect.left,
            y: event.clientY - rect.top
        };
    }

    function startDrawing(e) {
        isDrawing = true;
        const coords = getCoordinates(e);
        ctx.beginPath();
        ctx.moveTo(coords.x, coords.y);
        e.preventDefault();
    }

    function draw(e) {
        if (!isDrawing) return;
        const coords = getCoordinates(e);
        ctx.lineTo(coords.x, coords.y);
        ctx.stroke();
        e.preventDefault();
    }

    function stopDrawing() {
        isDrawing = false;
    }

    // Événements souris
    canvas.addEventListener('mousedown', startDrawing);
    canvas.addEventListener('mousemove', draw);
    canvas.addEventListener('mouseup', stopDrawing);
    canvas.addEventListener('mouseout', stopDrawing);

    // Événements tactiles
    canvas.addEventListener('touchstart', startDrawing, { passive: false });
    canvas.addEventListener('touchmove', draw, { passive: false });
    canvas.addEventListener('touchend', stopDrawing);
    canvas.addEventListener('touchcancel', stopDrawing);

    window.clearSignature = function() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        window.signatureBase64 = null;
        const status = document.getElementById('signature-status');
        if (status) status.style.display = 'none';
    };

    window.saveSignature = function() {
        const blank = document.createElement('canvas');
        blank.width = canvas.width;
        blank.height = canvas.height;
        if (canvas.toDataURL() === blank.toDataURL()) {
            alert("La signature est vide !");
            return;
        }

        window.signatureBase64 = canvas.toDataURL("image/png");
        const status = document.getElementById('signature-status');
        if (status) status.style.display = 'block';

        triggerSave(true);
    };
}

// ===================== PARTAGER =====================
function partagerFormation() {
    const url = window.location.origin + DETAILS_URL;
    if (navigator.clipboard) {
        navigator.clipboard.writeText(url).then(() => {
            const btn = document.querySelector('[onclick="partagerFormation()"]');
            if (btn) {
                const oldHtml = btn.innerHTML;
                btn.innerHTML = '<i class="fa-solid fa-check"></i>';
                btn.style.color = 'var(--success)';
                setTimeout(() => {
                    btn.innerHTML = oldHtml;
                    btn.style.color = '';
                }, 2000);
            }
        });
    } else {
        prompt("Copiez ce lien :", url);
    }
}
