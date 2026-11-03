/**
 * CVPRO — BOUCLIER ANTI-CAPTURE D ECRAN (v2.0)
 * Protection maximale contre les captures d ecran.
 * Le telechargement PDF reste TOTALEMENT autorise.
 *
 * Mecanismes de protection :
 *  1. Detection visibilitychange -> flou instantane de la page
 *  2. Interception PrintScreen + Ctrl+PrintScreen
 *  3. Blocage Ctrl+P (impression)
 *  4. CSS user-select:none sur le contenu protege
 *  5. CSS -webkit-user-drag:none
 *  6. Mutation Observer pour contrer les outils de capture tiers
 *  7. Overlay opaque sur perte de focus fenetre (Windows Snip & Sketch)
 */

(function () {
    'use strict';

    var CFG = {
        blurAmount: '18px',
        overlayOpacity: '0.97',
        overlayBg: '#0f1420',
        warningDuration: 2800,
        debugMode: false
    };

    function log() {
        if (CFG.debugMode) {
            var args = Array.prototype.slice.call(arguments);
            args.unshift('[AntiCapture]');
            console.log.apply(console, args);
        }
    }

    function injectProtectionStyles() {
        var style = document.createElement('style');
        style.id = 'valorapro-anticapture-css';
        style.textContent = [
            'body.screenshot-protected {',
            '  -webkit-user-select: none !important;',
            '  -moz-user-select: none !important;',
            '  -ms-user-select: none !important;',
            '  user-select: none !important;',
            '  -webkit-user-drag: none !important;',
            '}',
            'body.blurred-for-capture {',
            '  filter: blur(' + CFG.blurAmount + ') !important;',
            '  -webkit-filter: blur(' + CFG.blurAmount + ') !important;',
            '  pointer-events: none !important;',
            '  user-select: none !important;',
            '}',
            '#valorapro-capture-shield {',
            '  display: none;',
            '  position: fixed;',
            '  inset: 0;',
            '  z-index: 2147483647;',
            '  background: ' + CFG.overlayBg + ';',
            '  opacity: 0;',
            '  transition: opacity 0.08s ease;',
            '  flex-direction: column;',
            '  align-items: center;',
            '  justify-content: center;',
            '  gap: 16px;',
            '  pointer-events: all;',
            '}',
            '#valorapro-capture-shield.active {',
            '  display: flex !important;',
            '  opacity: ' + CFG.overlayOpacity + ';',
            '}',
            '#valorapro-capture-shield .shield-icon {',
            '  font-size: 3.5rem;',
            '  line-height: 1;',
            '  animation: shield-pulse 1.2s ease-in-out infinite;',
            '}',
            '#valorapro-capture-shield .shield-msg {',
            '  color: #ffffff;',
            '  font-family: Inter, -apple-system, sans-serif;',
            '  font-size: 1.05rem;',
            '  font-weight: 600;',
            '  letter-spacing: -0.01em;',
            '  text-align: center;',
            '  padding: 0 24px;',
            '  opacity: 0.9;',
            '}',
            '#valorapro-capture-shield .shield-sub {',
            '  color: rgba(255,255,255,0.5);',
            '  font-family: Inter, -apple-system, sans-serif;',
            '  font-size: 0.8rem;',
            '  text-align: center;',
            '  padding: 0 24px;',
            '}',
            '@keyframes shield-pulse {',
            '  0%, 100% { transform: scale(1); opacity: 1; }',
            '  50% { transform: scale(1.08); opacity: 0.75; }',
            '}',
            '@media print {',
            '  body > * { display: none !important; visibility: hidden !important; }',
            '  body::before {',
            '    content: "Impression desactivee. Utilisez le bouton Telecharger PDF.";',
            '    display: block !important;',
            '    font-size: 1.2rem;',
            '    color: #14213D;',
            '    padding: 40px;',
            '    font-family: sans-serif;',
            '    text-align: center;',
            '    margin-top: 20vh;',
            '  }',
            '}'
        ].join('\n');
        document.head.appendChild(style);
        log('Styles injectes');
    }

    function createShieldOverlay() {
        var existing = document.getElementById('valorapro-capture-shield');
        if (existing) return existing;
        var shield = document.createElement('div');
        shield.id = 'valorapro-capture-shield';
        shield.setAttribute('aria-hidden', 'true');
        shield.innerHTML = '<div class="shield-icon">\uD83D\uDD12</div>' +
            '<div class="shield-msg">Capture d\'e\u0301cran non autoris\u00e9e</div>' +
            '<div class="shield-sub">CVPro prot\u00e8ge votre contenu.<br>' +
            'Utilisez le bouton <strong style="color:#6C8CFF">T\u00e9l\u00e9charger PDF</strong> pour exporter.</div>';
        document.body.appendChild(shield);
        return shield;
    }

    var shieldTimeout = null;
    var shield = null;

    function activerBouclier(raison) {
        log('Bouclier active :', raison);
        if (!shield) return;
        // Ne jamais bloquer les pages de paiement
        if (window.location.pathname.indexOf('/paiement') !== -1) {
            return;
        }
        if (shieldTimeout) {
            clearTimeout(shieldTimeout);
            shieldTimeout = null;
        }
        shield.classList.add('active');
        document.body.classList.add('blurred-for-capture');
        shieldTimeout = setTimeout(desactiverBouclier, CFG.warningDuration);
    }

    function desactiverBouclier() {
        if (!shield) return;
        shield.classList.remove('active');
        document.body.classList.remove('blurred-for-capture');
        log('Bouclier desactive');
    }

    function setupVisibilityDetection() {
        document.addEventListener('visibilitychange', function () {
            if (document.hidden) {
                activerBouclier('visibilitychange');
            } else {
                desactiverBouclier();
            }
        });
    }

    function setupKeyboardInterception() {
        document.addEventListener('keydown', function (e) {
            if (e.key === 'PrintScreen' || e.code === 'PrintScreen') {
                e.preventDefault();
                activerBouclier('PrintScreen');
                setTimeout(function () {
                    try {
                        if (navigator.clipboard && navigator.clipboard.writeText) {
                            navigator.clipboard.writeText('Capture non autorisee — CVPro').catch(function(){});
                        }
                    } catch (ex) {}
                }, 200);
                return false;
            }
            if ((e.ctrlKey || e.metaKey) && e.key === 'p') {
                e.preventDefault();
                activerBouclier('Ctrl+P');
                return false;
            }
            if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'S') {
                e.preventDefault();
                activerBouclier('Ctrl+Shift+S');
                return false;
            }
            if ((e.ctrlKey || e.metaKey) && e.shiftKey && (e.key === '4' || e.key === '3')) {
                e.preventDefault();
                activerBouclier('macOS Screenshot');
                return false;
            }
        }, true);
    }

    function setupContextMenuProtection() {
        document.addEventListener('contextmenu', function (e) {
            var target = e.target;
            var isDownloadBtn = (
                target.closest('[data-download]') ||
                target.closest('.btn-download') ||
                target.closest('.export-btn') ||
                target.closest('a[href*="telecharger"]') ||
                target.closest('a[href*="download"]') ||
                target.closest('a[download]')
            );
            if (!isDownloadBtn) {
                e.preventDefault();
                return false;
            }
        });
    }

    function setupTextSelectionProtection() {
        document.body.classList.add('screenshot-protected');
        document.addEventListener('selectstart', function (e) {
            var target = e.target;
            var isFormElement = (
                target.tagName === 'INPUT' ||
                target.tagName === 'TEXTAREA' ||
                target.tagName === 'SELECT' ||
                target.isContentEditable ||
                target.closest('input') ||
                target.closest('textarea') ||
                target.closest('[contenteditable]')
            );
            if (!isFormElement) {
                e.preventDefault();
                return false;
            }
        });
    }

    function setupMutationObserver() {
        if (!window.MutationObserver) return;
        var observer = new MutationObserver(function (mutations) {
            mutations.forEach(function (mutation) {
                if (mutation.type === 'childList') {
                    mutation.removedNodes.forEach(function (node) {
                        if (node.id === 'valorapro-capture-shield') {
                            log('Tentative de suppression du bouclier detectee !');
                            setTimeout(function() {
                                shield = createShieldOverlay();
                            }, 100);
                        }
                    });
                }
            });
        });
        observer.observe(document.body, { childList: true, subtree: false });
    }

    function init() {
        log('Initialisation du bouclier anti-capture CVPro...');
        injectProtectionStyles();
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', function () {
                shield = createShieldOverlay();
                setupMutationObserver();
            });
        } else {
            shield = createShieldOverlay();
            setupMutationObserver();
        }
        setupVisibilityDetection();
        setupKeyboardInterception();
        setupContextMenuProtection();
        setupTextSelectionProtection();
        log('Bouclier anti-capture actif');
    }

    init();

})();
