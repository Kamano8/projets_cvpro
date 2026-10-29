/* ============================================================
   CVPro — Barre d'outils principale (toolbar.js)
   ============================================================ */

// ── Historique undo/redo ──────────────────────────────────────
const history = { stack: [], cursor: -1, maxSize: 50 };

function historySnapshot() {
    const cv = document.getElementById('apercu-cv');
    if (!cv) return;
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
    if (typeof showToast === 'function') showToast('↩ Action annulée');
}

function redo() {
    if (history.cursor >= history.stack.length - 1) return;
    history.cursor++;
    applyHistoryState(history.stack[history.cursor]);
    updateUndoRedo();
    if (typeof showToast === 'function') showToast('↪ Action rétablie');
}

function applyHistoryState(state) {
    const cv = document.getElementById('apercu-cv');
    if (!cv || !state) return;
    cv.innerHTML = state.html;
    cv.setAttribute('style', state.style);
}

function updateUndoRedo() {
    const btnUndo = document.getElementById('tb-undo');
    const btnRedo = document.getElementById('tb-redo');
    const topUndo = document.getElementById('top-undo');
    const topRedo = document.getElementById('top-redo');

    const canUndo = history.cursor > 0;
    const canRedo = history.cursor < history.stack.length - 1;

    if (btnUndo) btnUndo.disabled = !canUndo;
    if (btnRedo) btnRedo.disabled = !canRedo;
    if (topUndo) topUndo.disabled = !canUndo;
    if (topRedo) topRedo.disabled = !canRedo;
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

function applyColor(hex, save = true) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    // 1. Mettre à jour TOUTES les variables CSS custom possibles utilisées par les templates
    const colorVars = [
        '--accent-color', '--cv-color', '--primary', '--accent', 
        '--tech-bg', '--tech-accent', '--coral', '--terracotta', 
        '--teal', '--teal-light', '--navy', '--gold', '--gold-light',
        '--emerald-light', '--teal-dark',
        '--coral-dark', '--coral-light', '--border-gold', '--accent-glow',
        '--accent-subtle', '--accent-light', '--accent-dim'
    ];
    
    // Injecter un bloc <style> spécifique directement dans l'aperçu (priorité maximale, identique à applyBgColor)
    let dynamicStyle = document.getElementById('dynamic-color-override');
    if (!dynamicStyle) {
        dynamicStyle = document.createElement('style');
        dynamicStyle.id = 'dynamic-color-override';
        apercu.appendChild(dynamicStyle);
    } else {
        apercu.appendChild(dynamicStyle); // Toujours placer à la fin
    }
    
    let cssText = '#apercu-cv, #apercu-cv .page, :root {\n';
    colorVars.forEach(v => {
        cssText += `  ${v}: ${hex} !important;\n`;
    });
    cssText += '}\n';
    
    // 2. FORCER DIRECTEMENT LA COULEUR DE TOUS LES TEXTES D'ACCENT, TITRES, SOUS-TITRES ET ICÔNES
    cssText += `
    #apercu-cv .gold,
    #apercu-cv span.gold,
    #apercu-cv .lux-title,
    #apercu-cv .exp-company-lux,
    #apercu-cv .sec-title-lux i,
    #apercu-cv .contact-badge-lux i,
    #apercu-cv .sec-heading,
    #apercu-cv .section-title,
    #apercu-cv .sec-heading-red,
    #apercu-cv .accent-text,
    #apercu-cv .accent-color,
    #apercu-cv .titanium-role,
    #apercu-cv .contact-pill-tit i,
    #apercu-cv .header-title,
    #apercu-cv .contact-item i,
    #apercu-cv .highlight,
    #apercu-cv [data-cv="poste"],
    #apercu-cv .role-title,
    #apercu-cv .role,
    #apercu-cv .comp-badge,
    #apercu-cv .skill-badge-lux {
        color: ${hex} !important;
    }

    /* Bordures d'accent */
    #apercu-cv .sec-title-lux,
    #apercu-cv .lux-header,
    #apercu-cv .photo-frame-lux,
    #apercu-cv .photo-placeholder-lux,
    #apercu-cv .skill-badge-lux,
    #apercu-cv .titanium-header,
    #apercu-cv .photo-frame-tit,
    #apercu-cv .photo-placeholder-tit,
    #apercu-cv .sec-heading,
    #apercu-cv .section-title,
    #apercu-cv .border-accent {
        border-color: ${hex} !important;
    }

    /* Puces, dots et barres de progression */
    #apercu-cv .exp-timeline-item::before,
    #apercu-cv .dot.active,
    #apercu-cv .skill-bar-fill,
    #apercu-cv .progress-fill {
        background-color: ${hex} !important;
    }
    `;
    
    dynamicStyle.textContent = cssText;

    // Mettre à jour les variables directement en inline sur le conteneur
    colorVars.forEach(v => {
        apercu.style.setProperty(v, hex, 'important');
    });

    // 3. Mettre à jour les svg paths avec un fill fixe
    apercu.querySelectorAll('svg path[fill^="#"]').forEach(el => {
        el.setAttribute('fill', hex);
    });

    // 4. Mettre à jour l'affichage hex
    const hexDisplay = document.getElementById('color-hex-display');
    if (hexDisplay) hexDisplay.textContent = hex;

    // 5. Mettre à jour la barre de prévisualisation
    const previewBar = document.getElementById('color-preview-bar');
    if (previewBar) previewBar.style.background = hex;

    if (save) {
        historySnapshot();
        saveCVField('couleur_principale', hex);
    }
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
    } else {
        apercu.appendChild(dynamicBgStyle);
    }

    // Variables de fond utilisées par les différents templates
    const bgVars = ['--paper', '--bg', '--bg-page', '--card-bg', '--light-bg'];

    let cssText = '#apercu-cv, #apercu-cv .page {\n';
    bgVars.forEach(v => {
        cssText += `  ${v}: ${hex} !important;\n`;
    });
    cssText += '}\n';

    // Forcer le fond de la page du CV
    cssText += `#apercu-cv .page { background: ${hex} !important; background-color: ${hex} !important; }\n`;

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

function applyEnteteColor(hex, save = true) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    // Injecter un bloc <style> pour forcer la couleur de l'en-tête
    let dynamicEnteteStyle = document.getElementById('dynamic-entete-color-override');
    if (!dynamicEnteteStyle) {
        dynamicEnteteStyle = document.createElement('style');
        dynamicEnteteStyle.id = 'dynamic-entete-color-override';
        apercu.appendChild(dynamicEnteteStyle);
    } else {
        apercu.appendChild(dynamicEnteteStyle);
    }

    // Variables utilisées pour les en-têtes et panneaux latéraux
    const enteteVars = [
        '--sidebar-bg', '--bg-sidebar', '--dark-bg', '--obsidian', '--dark-surface', 
        '--slate-dark', '--dark-navy', '--navy-dark', '--sidebar-dark', '--dark-slate',
        '--header-bg'
    ];

    let cssText = '#apercu-cv, #apercu-cv .page, :root {\n';
    enteteVars.forEach(v => {
        cssText += `  ${v}: ${hex} !important;\n`;
    });
    cssText += `  --dark-surface: color-mix(in srgb, ${hex} 85%, #ffffff) !important;\n`;
    cssText += '}\n';

    // Forcer le fond des classes spécifiques d'en-tête et sidebars pour tous les modèles
    const enteteSelectors = [
        '.sidebar', '.left-panel', '.head', '.header', '.panel-left', 
        '.top-section', '.lux-header', '.header-banner', '.titanium-header',
        '.horizon-header', '.creative-header', '.creative-side-box',
        '.hero-banner', '.stripes-header', '.sidebar-dark', '.sidebar-teal',
        '.midnight-sidebar', '.header-container', '.prestige-header', '.side-block-art'
    ];
    cssText += enteteSelectors.map(s => `#apercu-cv ${s}`).join(', ') + ` { background-color: ${hex} !important; background: ${hex} !important; }\n`;

    dynamicEnteteStyle.textContent = cssText;

    enteteVars.forEach(v => {
        apercu.style.setProperty(v, hex, 'important');
    });

    // Mettre à jour les affichages
    const enteteHexDisplay = document.getElementById('entete-color-hex-display');
    if (enteteHexDisplay) enteteHexDisplay.textContent = hex;
    const entetePreview = document.getElementById('entete-color-preview-bar');
    if (entetePreview) entetePreview.style.background = hex;

    if (save) {
        historySnapshot();
        saveCVField('couleur_entete', hex);
    }
}

// ── Police ────────────────────────────────────────────────────
function filterFontList(query) {
    const q = (query || '').toLowerCase().trim();
    document.querySelectorAll('#font-grid-list .font-opt').forEach(el => {
        const name = el.dataset.name || '';
        const isMatch = !q || name.includes(q);
        el.style.display = isMatch ? 'flex' : 'none';
    });
}

function filterFontCat(cat, btn) {
    document.querySelectorAll('.fcat-pill').forEach(b => b.classList.remove('active'));
    if (btn) btn.classList.add('active');
    document.querySelectorAll('#font-grid-list .font-opt').forEach(el => {
        if (cat === 'all' || el.dataset.cat === cat) {
            el.style.display = 'flex';
        } else {
            el.style.display = 'none';
        }
    });
}

function selectFont(font, el) {
    document.querySelectorAll('.font-opt').forEach(f => f.classList.remove('active'));
    if (el) el.classList.add('active');
    const preview = document.getElementById('font-preview');
    if (preview) {
        preview.style.fontFamily = `"${font}", sans-serif`;
        preview.textContent = 'Aperçu — ' + font + ' — Amadou Kamano';
    }
}

function applySelectedFont() {
    const active = document.querySelector('.font-opt.active');
    if (!active) return;
    const font = active.querySelector('.fn').textContent.trim();
    applyFont(font);
}

function applyFont(font, save = true) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    apercu.style.fontFamily = `"${font}", sans-serif`;
    apercu.style.setProperty('--cv-font', `"${font}", sans-serif`, 'important');

    let dynamicFontStyle = document.getElementById('dynamic-font-override');
    if (!dynamicFontStyle) {
        dynamicFontStyle = document.createElement('style');
        dynamicFontStyle.id = 'dynamic-font-override';
        apercu.appendChild(dynamicFontStyle);
    } else {
        apercu.appendChild(dynamicFontStyle);
    }

    dynamicFontStyle.textContent = `
        #apercu-cv, #apercu-cv .page, #apercu-cv p, #apercu-cv div:not([class*="fa"]):not([class*="icon"]):not(i), #apercu-cv span:not([class*="fa"]):not([class*="icon"]):not(i), #apercu-cv h1, #apercu-cv h2, #apercu-cv h3, #apercu-cv h4, #apercu-cv li {
            font-family: "${font}", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        }
        #apercu-cv .fa, #apercu-cv .fas, #apercu-cv .far, #apercu-cv .fab, #apercu-cv .fa-solid, #apercu-cv .fa-regular, #apercu-cv .fa-brands, #apercu-cv i {
            font-family: "Font Awesome 6 Free", "Font Awesome 6 Brands", "FontAwesome" !important;
        }
    `;

    if (save) {
        historySnapshot();
        saveCVField('police', font);
        closeAllTbPanels();
        showToast('✓ Police appliquée : ' + font);
    }
}

// ── Taille du texte ───────────────────────────────────────────
function applyTextSize(val, save = true) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    const px = parseInt(val) || 11;
    // Facteur d'échelle relatif à la taille de base (11px)
    const scale = px / 11;

    let dynamicSizeStyle = document.getElementById('dynamic-size-override');
    if (!dynamicSizeStyle) {
        dynamicSizeStyle = document.createElement('style');
        dynamicSizeStyle.id = 'dynamic-size-override';
    }
    apercu.appendChild(dynamicSizeStyle);

    // Sélecteurs couvrant TOUS les templates (luxuria, classique, artistic, titanium, etc.)
    const bodySelectors = [
        '#apercu-cv p', '#apercu-cv li', '#apercu-cv td', '#apercu-cv dd',
        '#apercu-cv .exp-desc-lux', '#apercu-cv .exp-desc-art',
        '#apercu-cv .contact-badge-lux', '#apercu-cv .profil-text',
        '#apercu-cv .timeline-desc', '#apercu-cv .card-desc', '#apercu-cv .item-desc',
        '#apercu-cv .job-desc', '#apercu-cv .exp-content',
        '#apercu-cv .skill-item', '#apercu-cv .info-value',
        '#apercu-cv .detail-text', '#apercu-cv .description'
    ].join(', ');

    const titleSelectors = [
        '#apercu-cv h1', '#apercu-cv h2', '#apercu-cv h3', '#apercu-cv h4',
        '#apercu-cv .sec-title-lux', '#apercu-cv .section-title',
        '#apercu-cv .exp-role-lux', '#apercu-cv .name',
        '#apercu-cv .cv-name', '#apercu-cv .hero-name',
        '#apercu-cv .job-title', '#apercu-cv .subtitle'
    ].join(', ');

    const subSelectors = [
        '#apercu-cv .exp-date-lux', '#apercu-cv .exp-company-lux',
        '#apercu-cv .contact-text', '#apercu-cv .date-range',
        '#apercu-cv .company-name', '#apercu-cv .school-name',
        '#apercu-cv .degree', '#apercu-cv .period'
    ].join(', ');

    dynamicSizeStyle.textContent = `
        ${bodySelectors} {
            font-size: ${px}px !important;
        }
        ${titleSelectors} {
            font-size: ${Math.round(px * 1.45)}px !important;
        }
        ${subSelectors} {
            font-size: ${Math.max(7, Math.round(px * 0.82))}px !important;
        }
        #apercu-cv, #apercu-cv .page {
            font-size: ${px}px !important;
        }
    `;

    const sizeLabel = document.getElementById('size-label');
    if (sizeLabel) sizeLabel.textContent = px + 'px';

    if (save) {
        historySnapshot();
        saveCVField('taille_police', px);
    }
}

// ── Interligne ────────────────────────────────────────────────
function applyLineHeight(val, save = true) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    let dynamicLhStyle = document.getElementById('dynamic-lh-override');
    if (!dynamicLhStyle) {
        dynamicLhStyle = document.createElement('style');
        dynamicLhStyle.id = 'dynamic-lh-override';
    }
    apercu.appendChild(dynamicLhStyle);

    // Sélecteurs couvrant tous les templates
    const selectors = [
        '#apercu-cv', '#apercu-cv .page',
        '#apercu-cv p', '#apercu-cv li', '#apercu-cv div', '#apercu-cv span',
        '#apercu-cv td', '#apercu-cv dd',
        '#apercu-cv .exp-desc-lux', '#apercu-cv .list-lux',
        '#apercu-cv .exp-desc-art', '#apercu-cv .profil-text',
        '#apercu-cv .timeline-desc', '#apercu-cv .card-desc',
        '#apercu-cv .item-desc', '#apercu-cv .job-desc',
        '#apercu-cv .description', '#apercu-cv .exp-content',
        '#apercu-cv .detail-text'
    ].join(', ');

    dynamicLhStyle.textContent = `
        ${selectors} {
            line-height: ${val} !important;
        }
    `;

    const lhVal = document.getElementById('lh-val');
    if (lhVal) lhVal.textContent = val;

    if (save) {
        historySnapshot();
        saveCVField('espacement_ligne', val);
    }
}

// ── Espacement paragraphes ────────────────────────────────────
function applyParaSpacing(val, save = true) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    let dynamicParaStyle = document.getElementById('dynamic-para-override');
    if (!dynamicParaStyle) {
        dynamicParaStyle = document.createElement('style');
        dynamicParaStyle.id = 'dynamic-para-override';
    }
    apercu.appendChild(dynamicParaStyle);

    // Sélecteurs couvrant tous les templates
    const selectors = [
        '#apercu-cv p',
        '#apercu-cv .exp-timeline-item', '#apercu-cv .exp-item',
        '#apercu-cv .experience-item', '#apercu-cv .formation-item',
        '#apercu-cv .job-desc', '#apercu-cv .exp-desc-lux',
        '#apercu-cv .exp-desc-art', '#apercu-cv .profil-text',
        '#apercu-cv .timeline-desc', '#apercu-cv .card-desc',
        '#apercu-cv .item-desc', '#apercu-cv .description',
        '#apercu-cv .exp-content', '#apercu-cv .detail-text',
        '#apercu-cv .skill-group', '#apercu-cv .education-item',
        '#apercu-cv .section-block', '#apercu-cv .mb-4'
    ].join(', ');

    dynamicParaStyle.textContent = `
        ${selectors} {
            margin-bottom: ${val}px !important;
        }
    `;

    const paraVal = document.getElementById('para-val');
    if (paraVal) paraVal.textContent = val + 'px';

    if (save) {
        historySnapshot();
        saveCVField('espacement_paragraphes', val);
    }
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
const PHOTO_SELECTORS = [
    '.cv-photo', '.photo-profil', '.photo-wrap', '.photo-tech', '.photo-creative', '.photo-art',
    '.photo-frame-lux', '.photo-placeholder-lux',
    '.photo-frame-tit', '.photo-placeholder-tit',
    '.photo-square', '.photo-square img', '.photo-square .ph',
    '.photo-frame-stripe', '.photo-placeholder-stripe',
    '.prestige-photo-wrap', '.prestige-photo',
    '.photo-ring', '.photo-ring img', '.photo-ring .photo-placeholder',
    '.hero-avatar', '.profile-photo-wrap', '.profile-photo',
    '.avatar-img', '.photo-circle', '.photo-placeholder',
    '.photo-frame-hor', '.creative-photo', '.photo-box',
    '.header-photo',
    'img[class*="photo"]', 'img[class*="avatar"]',
    'div[class*="photo"]', 'div[class*="avatar"]'
];
const PHOTO_CONTAINERS = PHOTO_SELECTORS.join(', ');

function togglePhotoVisibility(show) {
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    let dynamicPhotoVisStyle = document.getElementById('dynamic-photo-vis-override');
    if (!dynamicPhotoVisStyle) {
        dynamicPhotoVisStyle = document.createElement('style');
        dynamicPhotoVisStyle.id = 'dynamic-photo-vis-override';
        apercu.appendChild(dynamicPhotoVisStyle);
    }

    const containerSelectors = PHOTO_SELECTORS.map(s => `#apercu-cv ${s}`).join(', ');
    dynamicPhotoVisStyle.textContent = show ? '' : `
        ${containerSelectors} {
            display: none !important;
        }
    `;
    historySnapshot();
}

function applyPhotoSize(val) {
    val = parseInt(val);
    const sizes = { 1: '70px', 2: '100px', 3: '135px' };
    const labels = { 1: 'Petite', 2: 'Normale', 3: 'Grande' };
    const size = sizes[val] || '100px';
    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    let dynamicPhotoSizeStyle = document.getElementById('dynamic-photo-size-override');
    if (!dynamicPhotoSizeStyle) {
        dynamicPhotoSizeStyle = document.createElement('style');
        dynamicPhotoSizeStyle.id = 'dynamic-photo-size-override';
        apercu.appendChild(dynamicPhotoSizeStyle);
    }

    const containerSelectors = PHOTO_SELECTORS.map(s => `#apercu-cv ${s}`).join(', ');

    dynamicPhotoSizeStyle.textContent = `
        ${containerSelectors} {
            width: ${size} !important;
            height: ${size} !important;
            max-width: ${size} !important;
            max-height: ${size} !important;
        }
    `;

    const label = document.getElementById('photo-size-val');
    if (label) label.textContent = labels[val] || 'Normale';
    historySnapshot();
}

function applyPhotoShape(shape, el, save = true) {
    if (el) {
        document.querySelectorAll('.shape-opt').forEach(s => s.classList.remove('active'));
        el.classList.add('active');
    } else {
        document.querySelectorAll('.shape-opt').forEach(s => {
            if (s.dataset.shape === shape || s.getAttribute('onclick')?.includes(shape)) {
                s.classList.add('active');
            } else {
                s.classList.remove('active');
            }
        });
    }

    const apercu = document.getElementById('apercu-cv');
    if (!apercu) return;

    let dynamicPhotoStyle = document.getElementById('dynamic-photo-shape-override');
    if (!dynamicPhotoStyle) {
        dynamicPhotoStyle = document.createElement('style');
        dynamicPhotoStyle.id = 'dynamic-photo-shape-override';
        apercu.appendChild(dynamicPhotoStyle);
    }

    // circle: 50%
    // rounded: 22% (coins doux arrondis, "comme cercle mais pas totalement cercle, juste en rond")
    // square: 2px (carré net)
    const map = { circle: '50%', rounded: '22%', square: '2px' };
    const radius = map[shape] || '50%';

    const allPhotoSelectors = [
        ...PHOTO_SELECTORS.map(s => `#apercu-cv ${s}`),
        ...PHOTO_SELECTORS.map(s => `#apercu-cv ${s} img`),
        ...PHOTO_SELECTORS.map(s => `#apercu-cv img${s}`),
        '#apercu-cv .photo-frame-lux',
        '#apercu-cv .photo-placeholder-lux',
        '#apercu-cv img[class*="photo"]',
        '#apercu-cv img[class*="avatar"]',
        '#apercu-cv div[class*="photo"]',
        '#apercu-cv div[class*="avatar"]',
        '#apercu-cv [class*="photo-frame"]',
        '#apercu-cv [class*="photo-placeholder"]'
    ].join(', ');

    dynamicPhotoStyle.textContent = `
        ${allPhotoSelectors} {
            border-radius: ${radius} !important;
            overflow: hidden !important;
        }
    `;

    // Sauvegarde automatique en base de données et dans le cache local
    if (save) {
        const toolbar = document.getElementById('cv-toolbar');
        const cvPk = toolbar ? (toolbar.dataset.cvPk || toolbar.getAttribute('data-cv-pk')) : '';
        if (cvPk) {
            try { localStorage.setItem('cv_forme_photo_' + cvPk, shape); } catch(e) {}
        }
        if (toolbar) {
            toolbar.setAttribute('data-cv-forme-photo', shape);
        }
        saveCVField('forme_photo', shape);
        flushPendingSaves();
        if (typeof majCV === 'function') {
            majCV('forme_photo', shape);
        }
        if (typeof showToast === 'function') {
            const labels = { circle: 'Cercle', rounded: 'Arrondi', square: 'Carré' };
            showToast('✓ Forme photo : ' + (labels[shape] || shape));
        }
    }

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
    if (typeof applyOptimalCVZoom === 'function') {
        setTimeout(applyOptimalCVZoom, 50);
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
// ── Sauvegarde AJAX ───────────────────────────────────────────
let pendingSaveTimer = null;
const pendingChanges = {};

function saveCVField(field, value) {
    pendingChanges[field] = value;
    clearTimeout(pendingSaveTimer);
    pendingSaveTimer = setTimeout(() => {
        flushPendingSaves();
    }, 350);
}

function flushPendingSaves() {
    const fieldKeys = Object.keys(pendingChanges);
    if (fieldKeys.length === 0) return;

    const fieldsToSend = { ...pendingChanges };
    fieldKeys.forEach(k => delete pendingChanges[k]);

    const toolbar = document.getElementById('cv-toolbar');
    if (!toolbar) return;
    const cvPk = toolbar.dataset.cvPk;
    const csrfToken = toolbar.dataset.csrf;

    const fd = new FormData();
    for (const [k, v] of Object.entries(fieldsToSend)) {
        fd.append(k, v);
    }

    fetch('/cv/api/cv/' + cvPk + '/maj/', {
        method: 'POST',
        body: fd,
        headers: { 'X-CSRFToken': csrfToken }
    })
    .then(res => {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        showToast('✓ Sauvegardé');
    })
    .catch(err => {
        console.error('Erreur sauvegarde CV:', err);
    });
}

// Sauvegarder immédiatement si on quitte la page
window.addEventListener('beforeunload', () => {
    flushPendingSaves();
});

function showToast(msg) {
    const el = document.getElementById('save-indicator');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 1800);
}

// ── Init ──────────────────────────────────────────────────────
function initToolbar() {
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
        'size-slider':       v => { document.getElementById('size-label').textContent = v + 'px'; applyTextSize(v); },
        'photo-size-slider': v => applyPhotoSize(parseInt(v)),
        'mg-top':            v => { document.getElementById('mg-top-val').textContent = v + 'mm'; applyMargins(); },
        'mg-bottom':         v => { document.getElementById('mg-bottom-val').textContent = v + 'mm'; applyMargins(); },
        'mg-left':           v => { document.getElementById('mg-left-val').textContent = v + 'mm'; applyMargins(); },
        'mg-right':          v => { document.getElementById('mg-right-val').textContent = v + 'mm'; applyMargins(); },
    };
    Object.entries(sliders).forEach(([id, fn]) => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', e => fn(e.target.value));
            el.addEventListener('change', () => flushPendingSaves());
        }
    });

    updateUndoRedo();

    // ── Appliquer immédiatement les valeurs sauvegardées au chargement ──
    const sizeSlider = document.getElementById('size-slider');
    if (sizeSlider && sizeSlider.value) {
        applyTextSize(sizeSlider.value, false);
    }

    const lhSlider = document.getElementById('lh-slider');
    if (lhSlider && lhSlider.value) {
        applyLineHeight(lhSlider.value, false);
    }

    const paraSlider = document.getElementById('para-slider');
    if (paraSlider && paraSlider.value) {
        applyParaSpacing(paraSlider.value, false);
    }

    const toolbarEl = document.getElementById('cv-toolbar');
    if (toolbarEl) {
        if (toolbarEl.dataset.cvPolice) {
            applyFont(toolbarEl.dataset.cvPolice, false);
        }
        if (toolbarEl.dataset.cvColor) {
            applyColor(toolbarEl.dataset.cvColor, false);
        }
        if (toolbarEl.dataset.cvEntete) {
            applyEnteteColor(toolbarEl.dataset.cvEntete, false);
        }
    }

    // Appliquer la forme photo enregistrée en base ou dans le cache
    let initialShape = 'circle';
    if (toolbarEl) {
        const cvPk = toolbarEl.dataset.cvPk || toolbarEl.getAttribute('data-cv-pk');
        initialShape = toolbarEl.getAttribute('data-cv-forme-photo')
            || toolbarEl.dataset.cvFormePhoto 
            || localStorage.getItem('cv_forme_photo_' + cvPk) 
            || 'circle';
    }
    applyPhotoShape(initialShape, null, false);
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initToolbar);
} else {
    initToolbar();
}
