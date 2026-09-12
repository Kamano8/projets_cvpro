/* ============================================================
   CVPro — Barre d'outils principale (toolbar.js)
   ============================================================ */

// ── Historique undo/redo ──────────────────────────────────────
const history = { stack: [], cursor: -1, maxSize: 50 };

function historySnapshot() {
    const cv = document.getElementById('apercu-cv');
    const state = {
        html: cv.innerHTML,
        style: cv.getAttribute('style') || '',
    };
    history.stack = history.stack.slice(0, history.cursor + 1);
    history.stack.push(state);
    if (history.stack.length > history.maxSize) history.stack.shift();
    history.cursor = history.stack.length - 1;
    updateUndoRedo();
}

function undo() {
    if (history.cursor <= 0) return;
    history.cursor--;
    applyHistoryState(history.stack[history.cursor]);
    updateUndoRedo();
}

function redo() {
    if (history.cursor >= history.stack.length - 1) return;
    history.cursor++;
    applyHistoryState(history.stack[history.cursor]);
    updateUndoRedo();
}

function applyHistoryState(state) {
    const cv = document.getElementById('apercu-cv');
    cv.innerHTML = state.html;
    cv.setAttribute('style', state.style);
}

function updateUndoRedo() {
    const btnUndo = document.getElementById('tb-undo');
    const btnRedo = document.getElementById('tb-redo');
    if (btnUndo) btnUndo.disabled = history.cursor <= 0;
    if (btnRedo) btnRedo.disabled = history.cursor >= history.stack.length - 1;
}

// ── Panneaux flottants ────────────────────────────────────────
let activePanel = null;

function toggleTbPanel(id) {
    const panel = document.getElementById(id);
    const overlay = document.getElementById('tb-overlay');
    if (!panel) return;
    const isOpen = panel.classList.contains('open');
    closeAllTbPanels();
    if (!isOpen) {
        panel.classList.add('open');
        if (overlay) {
            overlay.classList.add('show');
            overlay.style.display = 'block';
        }
        activePanel = id;
        document.querySelectorAll('.tb-btn').forEach(b => {
            if (b.dataset.panel === id) b.classList.add('active');
        });
    }
}

function closeAllTbPanels() {
    document.querySelectorAll('.tp').forEach(p => p.classList.remove('open'));
    const overlay = document.getElementById('tb-overlay');
    if (overlay) {
        overlay.classList.remove('show');
        overlay.style.display = 'none';
    }
    document.querySelectorAll('.tb-btn').forEach(b => b.classList.remove('active'));
    activePanel = null;
}

// ── Couleur ───────────────────────────────────────────────────
function selectColor(hex, el) {
    document.querySelectorAll('.cswatch').forEach(s => s.classList.remove('active'));
    if (el) el.classList.add('active');
    const colorInput = document.getElementById('color-custom-input');
    const previewBar = document.getElementById('color-preview-bar');
    const hexDisplay = document.getElementById('color-hex-display');
    if (colorInput) colorInput.value = hex;
    if (previewBar) previewBar.style.background = hex;
    if (hexDisplay) hexDisplay.textContent = hex;
    applyColor(hex);
}

function applyColor(hex) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    // 1. Mettre à jour TOUTES les variables CSS custom possibles utilisées par les templates
    const colorVars = [
        '--accent-color', '--cv-color', '--primary', '--accent', 
        '--tech-bg', '--tech-accent', '--coral', '--terracotta', 
        '--teal', '--teal-light', '--navy'
    ];
    
    // Injecter un bloc <style> spécifique pour forcer les variables (surpasse :root)
    let dynamicStyle = document.getElementById('dynamic-color-override');
    if (!dynamicStyle) {
        dynamicStyle = document.createElement('style');
        dynamicStyle.id = 'dynamic-color-override';
        apercu.appendChild(dynamicStyle);
    }
    
    let cssText = '#apercu-cv {\n';
    colorVars.forEach(v => {
        cssText += `  ${v}: ${hex} !important;\n`;
    });
    cssText += '}\n';
    
    // Forcer la couleur de texte pour les éléments spécifiques si besoin
    cssText += `#apercu-cv .accent-text, #apercu-cv .accent-color { color: ${hex} !important; }\n`;
    cssText += `#apercu-cv .skill-bar-fill, #apercu-cv .progress-fill { background-color: ${hex} !important; }\n`;
    
    dynamicStyle.textContent = cssText;

    // 2. Mettre à jour les svg paths avec un fill fixe
    apercu.querySelectorAll('svg path[fill^="#"]').forEach(el => {
        el.setAttribute('fill', hex);
    });

    // 3. Mettre à jour l'affichage hex
    const hexDisplay = document.getElementById('color-hex-display');
    if (hexDisplay) hexDisplay.textContent = hex;

    // 4. Mettre à jour la barre de prévisualisation
    const previewBar = document.getElementById('color-preview-bar');
    if (previewBar) previewBar.style.background = hex;

    historySnapshot();
    saveCVField('couleur_principale', hex);
}

// ── Couleur de fond ──────────────────────────────────────────
function selectBgColor(hex, el) {
    document.querySelectorAll('.cswatch-bg').forEach(s => s.classList.remove('active'));
    if (el) el.classList.add('active');
    const bgInput = document.getElementById('bg-color-custom-input');
    const bgPreview = document.getElementById('bg-color-preview-bar');
    const bgHexDisplay = document.getElementById('bg-color-hex-display');
    if (bgInput) bgInput.value = hex;
    if (bgPreview) bgPreview.style.background = hex;
    if (bgHexDisplay) bgHexDisplay.textContent = hex;
    applyBgColor(hex);
}

function applyBgColor(hex) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    // Injecter un bloc <style> pour forcer la couleur de fond
    let dynamicBgStyle = document.getElementById('dynamic-bg-color-override');
    if (!dynamicBgStyle) {
        dynamicBgStyle = document.createElement('style');
        dynamicBgStyle.id = 'dynamic-bg-color-override';
        apercu.appendChild(dynamicBgStyle);
    }

    // Variables de fond utilisées par les différents templates
    const bgVars = ['--paper', '--bg', '--bg-page'];

    let cssText = '#apercu-cv {\n';
    bgVars.forEach(v => {
        cssText += `  ${v}: ${hex} !important;\n`;
    });
    cssText += '}\n';

    // Forcer le fond de la page du CV
    cssText += `#apercu-cv .page { background: ${hex} !important; }\n`;

    dynamicBgStyle.textContent = cssText;

    // Mettre à jour les affichages
    const bgHexDisplay = document.getElementById('bg-color-hex-display');
    if (bgHexDisplay) bgHexDisplay.textContent = hex;
    const bgPreview = document.getElementById('bg-color-preview-bar');
    if (bgPreview) bgPreview.style.background = hex;

    historySnapshot();
    saveCVField('couleur_secondaire', hex);
}

// ── Couleur d'en-tête/bandeau ────────────────────────────────
function selectEnteteColor(hex, el) {
    document.querySelectorAll('.cswatch-entete').forEach(s => s.classList.remove('active'));
    if (el) el.classList.add('active');
    const enteteInput = document.getElementById('entete-color-custom-input');
    const entetePreview = document.getElementById('entete-color-preview-bar');
    const enteteHexDisplay = document.getElementById('entete-color-hex-display');
    if (enteteInput) enteteInput.value = hex;
    if (entetePreview) entetePreview.style.background = hex;
    if (enteteHexDisplay) enteteHexDisplay.textContent = hex;
    applyEnteteColor(hex);
}

function applyEnteteColor(hex) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    // Injecter un bloc <style> pour forcer la couleur de l'en-tête
    let dynamicEnteteStyle = document.getElementById('dynamic-entete-color-override');
    if (!dynamicEnteteStyle) {
        dynamicEnteteStyle = document.createElement('style');
        dynamicEnteteStyle.id = 'dynamic-entete-color-override';
        apercu.appendChild(dynamicEnteteStyle);
    }

    // Variables utilisées pour les en-têtes et panneaux latéraux
    const enteteVars = ['--sidebar-bg', '--dark-bg'];

    let cssText = '#apercu-cv {\n';
    enteteVars.forEach(v => {
        cssText += `  ${v}: ${hex} !important;\n`;
    });
    cssText += '}\n';

    // Forcer le fond des classes spécifiques d'en-tête et sidebars si elles ont un bg défini en dur
    const enteteSelectors = [
        '.sidebar', '.left-panel', '.head', '.header', '.panel-left', '.top-section'
    ];
    // On cible ces éléments pour modifier leur background direct
    cssText += enteteSelectors.map(s => `#apercu-cv ${s}`).join(', ') + ` { background-color: ${hex} !important; }\n`;

    dynamicEnteteStyle.textContent = cssText;

    // Mettre à jour les affichages
    const enteteHexDisplay = document.getElementById('entete-color-hex-display');
    if (enteteHexDisplay) enteteHexDisplay.textContent = hex;
    const entetePreview = document.getElementById('entete-color-preview-bar');
    if (entetePreview) entetePreview.style.background = hex;

    historySnapshot();
    saveCVField('couleur_entete', hex);
}

// ── Police ────────────────────────────────────────────────────
function selectFont(font, el) {
    document.querySelectorAll('.font-opt').forEach(f => f.classList.remove('active'));
    if (el) el.classList.add('active');
    document.getElementById('font-preview').style.fontFamily = font;
    document.getElementById('font-preview').textContent = 'Aperçu — ' + font + ' — Jean Dupont';
}

function applySelectedFont() {
    const active = document.querySelector('.font-opt.active');
    if (!active) return;
    const font = active.querySelector('.fn').textContent.trim();
    applyFont(font);
}

function applyFont(font) {
    document.getElementById('apercu-cv').style.fontFamily = font;
    historySnapshot();
    saveCVField('police', font);
    closeAllTbPanels();
}

// ── Taille du texte ───────────────────────────────────────────
function applyTextSize(val) {
    const sizes = { '1': '10px', '2': '11px', '3': '13px' };
    const labels = { '1': 'Petit', '2': 'Normal', '3': 'Grand' };
    const apercu = document.getElementById('apercu-cv');
    apercu.style.fontSize = sizes[val] || '11px';
    document.getElementById('size-label').textContent = labels[val] || 'Normal';
    historySnapshot();
    saveCVField('taille_police', val === '1' ? 10 : val === '3' ? 13 : 11);
}

// ── Interligne ────────────────────────────────────────────────
function applyLineHeight(val) {
    document.getElementById('apercu-cv').style.lineHeight = val;
    document.getElementById('lh-val').textContent = val;
    historySnapshot();
    saveCVField('espacement_ligne', val);
}

function applyParaSpacing(val) {
    const apercu = document.getElementById('apercu-cv');
    apercu.querySelectorAll('p, .job-desc, .profil-text, .exp-desc-art, .timeline-desc, .card-desc, .item-desc').forEach(el => {
        el.style.marginBottom = val + 'px';
    });
    document.getElementById('para-val').textContent = val + 'px';
    historySnapshot();
    saveCVField('espacement_paragraphes', val);
}

// ── Marges ────────────────────────────────────────────────────
function applyMargins() {
    const t = document.getElementById('mg-top').value;
    const b = document.getElementById('mg-bottom').value;
    const l = document.getElementById('mg-left').value;
    const r = document.getElementById('mg-right').value;
    const apercu = document.getElementById('apercu-cv');

    // Sélecteurs de conteneurs de contenu, par ordre de priorité selon les templates
    const candidates = [
        '.content',       // classique, moderne, minimaliste, circulaire, cv, elegant
        '.content-art',   // artistic
        '.content-ex',    // executive
        '.page',          // tech, creative, minimaliste (padding direct sur .page)
    ];

    let applied = false;
    for (const sel of candidates) {
        const el = apercu.querySelector(sel);
        if (el) {
            el.style.padding = `${t}mm ${r}mm ${b}mm ${l}mm`;
            applied = true;
            break;
        }
    }
    if (!applied) {
        apercu.style.padding = `${t}mm ${r}mm ${b}mm ${l}mm`;
    }

    document.getElementById('mg-top-val').textContent = t + 'mm';
    document.getElementById('mg-bottom-val').textContent = b + 'mm';
    document.getElementById('mg-left-val').textContent = l + 'mm';
    document.getElementById('mg-right-val').textContent = r + 'mm';
    historySnapshot();
    saveCVField('marges', parseInt(l));
}

// ── Photo ─────────────────────────────────────────────────────
const PHOTO_CONTAINERS = '.cv-photo, .photo-profil, .photo-wrap, .photo-tech, .photo-creative, .photo-art';

function togglePhotoVisibility(show) {
    document.getElementById('apercu-cv').querySelectorAll(PHOTO_CONTAINERS)
        .forEach(p => { p.style.display = show ? '' : 'none'; });
    historySnapshot();
}

function applyPhotoSize(val) {
    val = parseInt(val);
    const sizes = { 1: '60px', 2: '90px', 3: '130px' };
    const labels = { 1: 'Petite', 2: 'Normale', 3: 'Grande' };
    const size = sizes[val] || '90px';
    const apercu = document.getElementById('apercu-cv');

    // Conteneurs carrés
    apercu.querySelectorAll('.cv-photo, .photo-profil, .photo-wrap, .photo-tech, .photo-creative')
        .forEach(p => { p.style.width = size; p.style.height = size; });

    // photo-art : format rectangulaire, hauteur seulement
    apercu.querySelectorAll('.photo-art')
        .forEach(p => { p.style.height = size; });

    // Les img à l'intérieur suivent le conteneur
    apercu.querySelectorAll(PHOTO_CONTAINERS.split(', ').map(s => s + ' img').join(', '))
        .forEach(img => { img.style.width = '100%'; img.style.height = '100%'; img.style.objectFit = 'cover'; });

    const label = document.getElementById('photo-size-val');
    if (label) label.textContent = labels[val] || 'Normale';
    historySnapshot();
}

function applyPhotoShape(shape, el) {
    document.querySelectorAll('.shape-opt').forEach(s => s.classList.remove('active'));
    if (el) el.classList.add('active');
    const map = { circle: '50%', square: '0%', rect: '8px' };
    const radius = map[shape] || '0%';
    document.getElementById('apercu-cv').querySelectorAll(PHOTO_CONTAINERS)
        .forEach(p => {
            p.style.borderRadius = radius;
            if (shape === 'rect') { p.style.width = '80px'; p.style.height = '110px'; }
        });
    historySnapshot();
}

// ── Carousel modèles ──────────────────────────────────────────
function scrollModels(dir) {
    const grid = document.getElementById('models-grid');
    if (grid) grid.scrollBy({ left: dir * 320, behavior: 'smooth' });
}

// ── Aperçu plein écran ────────────────────────────────────────
function togglePreview() {
    const panelLeft = document.querySelector('.panel-left');
    const panelRight = document.querySelector('.panel-right');
    const toolbar = document.getElementById('cv-toolbar');
    const isPreview = document.body.classList.toggle('preview-mode');
    if (isPreview) {
        panelLeft.style.display = 'none';
        panelRight.style.width = '100%';
        toolbar.style.display = 'none';
        document.getElementById('tb-preview-exit').style.display = 'flex';
    } else {
        panelLeft.style.display = '';
        panelRight.style.width = '';
        toolbar.style.display = '';
        document.getElementById('tb-preview-exit').style.display = 'none';
    }
}

// ── Export ────────────────────────────────────────────────────
function exportPDF() {
    const cvPk = document.getElementById('cv-toolbar').dataset.cvPk;
    window.location.href = '/export/' + cvPk + '/';
    closeAllTbPanels();
}

function copyShareLink() {
    const cvPk = document.getElementById('cv-toolbar').dataset.cvPk;
    const url = window.location.origin + '/cv/' + cvPk + '/';
    navigator.clipboard.writeText(url).then(() => {
        showToast('Lien copié !');
    });
    closeAllTbPanels();
}

// ── Sauvegarde AJAX ───────────────────────────────────────────
let saveTimer = null;
function saveCVField(field, value) {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
        const cvPk = document.getElementById('cv-toolbar').dataset.cvPk;
        const csrfToken = document.getElementById('cv-toolbar').dataset.csrf;
        const fd = new FormData();
        fd.append(field, value);
        fetch('/cv/api/cv/' + cvPk + '/maj/', {
            method: 'POST',
            body: fd,
            headers: { 'X-CSRFToken': csrfToken }
        }).then(() => showToast('✓ Sauvegardé'));
    }, 400);
}

function showToast(msg) {
    const el = document.getElementById('save-indicator');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 1800);
}

// ── Init ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    historySnapshot();

    const overlay = document.getElementById('tb-overlay');
    if (overlay) overlay.addEventListener('click', closeAllTbPanels);

    const colorInput = document.getElementById('color-custom-input');
    if (colorInput) {
        colorInput.addEventListener('input', e => {
            const hex = e.target.value;
            const previewBar = document.getElementById('color-preview-bar');
            const hexDisplay = document.getElementById('color-hex-display');
            if (previewBar) previewBar.style.background = hex;
            if (hexDisplay) hexDisplay.textContent = hex;
            // Décocher les swatches car c'est une couleur personnalisée
            document.querySelectorAll('.cswatch').forEach(s => s.classList.remove('active'));
            applyColor(hex);
        });
    }

    const bgColorInput = document.getElementById('bg-color-custom-input');
    if (bgColorInput) {
        bgColorInput.addEventListener('input', e => {
            const hex = e.target.value;
            const bgPreview = document.getElementById('bg-color-preview-bar');
            const bgHexDisplay = document.getElementById('bg-color-hex-display');
            if (bgPreview) bgPreview.style.background = hex;
            if (bgHexDisplay) bgHexDisplay.textContent = hex;
            document.querySelectorAll('.cswatch-bg').forEach(s => s.classList.remove('active'));
            applyBgColor(hex);
        });
    }

    const enteteColorInput = document.getElementById('entete-color-custom-input');
    if (enteteColorInput) {
        enteteColorInput.addEventListener('input', e => {
            const hex = e.target.value;
            const entetePreview = document.getElementById('entete-color-preview-bar');
            const enteteHexDisplay = document.getElementById('entete-color-hex-display');
            if (entetePreview) entetePreview.style.background = hex;
            if (enteteHexDisplay) enteteHexDisplay.textContent = hex;
            document.querySelectorAll('.cswatch-entete').forEach(s => s.classList.remove('active'));
            applyEnteteColor(hex);
        });
    }

    const sliders = {
        'lh-slider':         v => { document.getElementById('lh-val').textContent = v; applyLineHeight(v); },
        'para-slider':       v => { document.getElementById('para-val').textContent = v + 'px'; applyParaSpacing(v); },
        'size-slider':       v => applyTextSize(v),
        'photo-size-slider': v => applyPhotoSize(parseInt(v)),
        'mg-top':            v => { document.getElementById('mg-top-val').textContent = v + 'mm'; applyMargins(); },
        'mg-bottom':         v => { document.getElementById('mg-bottom-val').textContent = v + 'mm'; applyMargins(); },
        'mg-left':           v => { document.getElementById('mg-left-val').textContent = v + 'mm'; applyMargins(); },
        'mg-right':          v => { document.getElementById('mg-right-val').textContent = v + 'mm'; applyMargins(); },
    };
    Object.entries(sliders).forEach(([id, fn]) => {
        const el = document.getElementById(id);
        if (el) el.addEventListener('input', e => fn(e.target.value));
    });

    updateUndoRedo();
});
