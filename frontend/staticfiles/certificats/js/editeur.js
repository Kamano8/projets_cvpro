// ===================== CONFIGURATION =====================
const editorPage = document.getElementById('editor-page');
const csrfMeta = document.querySelector('meta[name="csrf-token"]');
const csrfToken = csrfMeta ? csrfMeta.content : '';
const SAVE_URL = editorPage.dataset.saveUrl;
const GENERATE_URL = editorPage.dataset.generateUrl;
const DETAILS_URL = editorPage.dataset.detailsUrl;

// ===================== TABS =====================
    function switchTab(btn, panelId) {
        document.querySelectorAll('.sidebar-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(panelId).classList.add('active');
        
        // Redimensionner le canvas si l'onglet Images est ouvert
        if (panelId === 'tab-images' && typeof resizeCanvas === 'function') {
            setTimeout(resizeCanvas, 50); // Petit délai pour laisser le display: block s'appliquer
        }
    }

    function openImportPanel() {
        const importBtn = document.getElementById('tab-import-btn');
        switchTab(importBtn, 'tab-import');
    }

    // ===================== PREVIEW SCALING =====================
    let currentScale = 1;

    function fitPreview() {
        const area = document.getElementById('preview-area');
        const canvas = document.getElementById('preview-canvas');
        const certW = 794;
        const certH = 561;
        const areaW = area.clientWidth - 80;
        const areaH = area.clientHeight - 100;
        const scaleX = areaW / certW;
        const scaleY = areaH / certH;
        currentScale = Math.min(scaleX, scaleY, 1);
        canvas.style.transform = `scale(${currentScale})`;
    }

    function zoomIn()    { currentScale = Math.min(currentScale + 0.1, 1.5); document.getElementById('preview-canvas').style.transform = `scale(${currentScale})`; }
    function zoomOut()   { currentScale = Math.max(currentScale - 0.1, 0.3); document.getElementById('preview-canvas').style.transform = `scale(${currentScale})`; }
    function zoomReset() { fitPreview(); }

    window.addEventListener('resize', fitPreview);
    window.addEventListener('DOMContentLoaded', fitPreview);

    // ===================== AUTO-SAVE =====================
    let saveTimer = null;
    const savingBadge = document.getElementById('saving-badge');

    function showSaving() {
        savingBadge.classList.add('show');
    }
    function hideSaving() {
        savingBadge.classList.remove('show');
    }

    function collectFormData() {
        const formData = new FormData();
        
        // Collecter les inputs classiques
        document.querySelectorAll('.auto-save').forEach(input => {
            if (input.type === 'radio' && !input.checked) return;
            if (input.type === 'checkbox') {
                formData.append(input.name, input.checked ? 'true' : 'false');
                return;
            }
            formData.append(input.name, input.value);
        });
        
        // Collecter les fichiers (Logo, Signature, Fond, etc.)
        document.querySelectorAll('.auto-save-file').forEach(input => {
            if (input.files.length > 0) {
                formData.append(input.name, input.files[0]);
            }
        });
        
        return formData;
    }

    function triggerSave() {
        showSaving();
        clearTimeout(saveTimer);
        saveTimer = setTimeout(() => {
            const formData = collectFormData();
            formData.append('csrfmiddlewaretoken', csrfToken);
            // Récupérer l'éventuelle signature en base64
            if (window.signatureBase64) {
                formData.append('signature_base64', window.signatureBase64);
            }

            fetch(SAVE_URL, { method: 'POST', body: formData })
                .then(r => r.json())
                .then(data => {
                    if (data.success) refreshPreview();
                    hideSaving();
                })
                .catch(() => hideSaving());
        }, 600);
    }
    
    function saveSettings() {
        triggerSave();
    }

    function saveField(name, value) {
        triggerSave();
    }

    document.querySelectorAll('.auto-save, .auto-save-file').forEach(el => {
        const evt = (el.type === 'radio' || el.type === 'color' || el.type === 'file' || el.type === 'checkbox') ? 'change' : 'input';
        el.addEventListener(evt, function() {
            // Radio styling
            if (this.type === 'radio' && this.name === 'nom_modele_html') {
                document.querySelectorAll('.model-card').forEach(c => c.classList.remove('selected'));
                this.parentElement.classList.add('selected');
            }
            triggerSave();
        });
    });

    // ===================== PREVIEW REFRESH =====================
    function refreshPreview() {
        const frame = document.getElementById('preview-frame');
        frame.src = frame.src.split('?')[0] + '?t=' + Date.now();
    }

    // ===================== COLOR SYNC =====================
    function syncColor(colorPicker, fieldName) {
        const textInput = document.querySelector(`input[name="${fieldName}"]`);
        if (textInput) {
            textInput.value = colorPicker.value;
            saveField(fieldName, colorPicker.value);
        }
    }
    function syncColorText(textInput) {
        const wrap = textInput.closest('.color-input-wrap');
        const colorPicker = wrap.querySelector('input[type="color"]');
        if (/^#[0-9a-fA-F]{6}$/.test(textInput.value)) {
            colorPicker.value = textInput.value;
        }
    }

    // ===================== IMPORT =====================
    function updateFileLabel(input) {
        const label = document.getElementById('file-label');
        if (input.files[0]) {
            label.textContent = '📎 ' + input.files[0].name;
            label.style.display = 'block';
        }
    }

    function handleImportAndGenerate() {
        const fileInput = document.getElementById('excel-file');
        if (!fileInput.files[0]) {
            alert('Veuillez sélectionner un fichier Excel (.xlsx).');
            return;
        }
        const btn = document.getElementById('btn-generer');
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Génération en cours…';
        btn.disabled = true;

        let fd = new FormData();
        fd.append('fichier_excel', fileInput.files[0]);
        fd.append('csrfmiddlewaretoken', csrfToken);

        fetch(GENERATE_URL, { method: 'POST', body: fd })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    window.location.href = DETAILS_URL;
                } else {
                    alert('Erreur : ' + data.error);
                    btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Générer les Certificats';
                    btn.disabled = false;
                }
            })
            .catch(() => {
                alert("Une erreur s'est produite.");
                btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Générer les Certificats';
                btn.disabled = false;
            });
    }

    // ===================== AI ASSISTANT =====================
    function openAIAssistant(field) {
        alert("✨ Assistant IA — Champ : " + field + "\n\nCette fonctionnalité arrive prochainement !");
    }

    // ===================== GESTION DU PAD DE SIGNATURE =====================
    const canvas = document.getElementById('signature-pad');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        let isDrawing = false;
        
        // Ajuster la taille du canvas
        window.resizeCanvas = function() {
            const ratio =  Math.max(window.devicePixelRatio || 1, 1);
            canvas.width = canvas.offsetWidth * ratio;
            canvas.height = canvas.offsetHeight * ratio;
            ctx.scale(ratio, ratio);
            ctx.strokeStyle = '#000000';
            ctx.lineWidth = 2;
            ctx.lineCap = 'round';
            ctx.lineJoin = 'round';
        };
        
        window.addEventListener("resize", resizeCanvas);
        // Ne pas appeler tout de suite, sera appelé par switchTab
        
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

        // Mouse Events
        canvas.addEventListener('mousedown', startDrawing);
        canvas.addEventListener('mousemove', draw);
        canvas.addEventListener('mouseup', stopDrawing);
        canvas.addEventListener('mouseout', stopDrawing);

        // Touch Events
        canvas.addEventListener('touchstart', startDrawing, {passive: false});
        canvas.addEventListener('touchmove', draw, {passive: false});
        canvas.addEventListener('touchend', stopDrawing);
        canvas.addEventListener('touchcancel', stopDrawing);

        window.clearSignature = function() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            window.signatureBase64 = null;
            document.getElementById('signature-status').style.display = 'none';
        };

        window.saveSignature = function() {
            // Vérifier si le canvas est vide (très simple vérif)
            const blank = document.createElement('canvas');
            blank.width = canvas.width;
            blank.height = canvas.height;
            if (canvas.toDataURL() === blank.toDataURL()) {
                alert("La signature est vide !");
                return;
            }
            
            // Exporter en PNG transparent
            window.signatureBase64 = canvas.toDataURL("image/png");
            document.getElementById('signature-status').style.display = 'block';
            
            // Déclencher une sauvegarde automatique de l'éditeur
            triggerSave();
        };
    }
    // ===================== PARTAGER =====================
    function partagerFormation() {
        // Copie le lien de la page de détails dans le presse-papier
        const url = window.location.origin + DETAILS_URL;
        if (navigator.clipboard) {
            navigator.clipboard.writeText(url).then(() => {
                const btn = document.querySelector('[onclick="partagerFormation()"]');
                const oldHtml = btn.innerHTML;
                btn.innerHTML = '<i class="fa-solid fa-check"></i> Copié !';
                btn.style.color = '#86efac';
                setTimeout(() => { btn.innerHTML = oldHtml; btn.style.color = ''; }, 2000);
            });
        } else {
            prompt("Copiez ce lien :", url);
        }
    }

    // ===================== CONFIRMATION DES FORMULAIRES =====================
    document.querySelectorAll('form[data-confirm]').forEach(form => {
        form.addEventListener('submit', (e) => {
            if (!window.confirm(form.dataset.confirm)) {
                e.preventDefault();
            }
        });
    });
