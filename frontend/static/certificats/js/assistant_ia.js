/**
 * Assistant IA - Création de Formations & Certificats
 * Script interactif complet du parcours en 7 étapes
 */

(function () {
    'use strict';

    // État global du parcours
    let state = {
        brouillonId: null,
        etapeCourante: 1,
        maxEtapeAtteinte: 1,
        fichierSelectionne: null,
        analyse: null,
        corrections: [],
        formationData: {},
        modeleChoisi: 'moderne',
        couleurs: { primaire: '#2563EB', secondaire: '#1E293B', accent: '#38BDF8' },
        police: 'Inter',
        varianteChoisie: 1,
        contenuTextes: {},
        hasSignature: false,
        recapData: null
    };

    // Initialisation au chargement du DOM
    document.addEventListener('DOMContentLoaded', () => {
        initCSRF();
        initStepper();
        initEtape1Upload();
        initEtape2Corrections();
        initEtape3Formation();
        initEtape4Modeles();
        initEtape5Contenu();
        initEtape6Validation();
        initEtape7Generation();

        // Récupération éventuelle de brouillonId depuis le template
        const rootEl = document.getElementById('assistant-wizard-root');
        if (rootEl && rootEl.dataset.brouillonId) {
            state.brouillonId = parseInt(rootEl.dataset.brouillonId, 10);
            const etapeInit = parseInt(rootEl.dataset.etapeInitiale, 10) || 1;
            allerAEtape(etapeInit);
        } else {
            allerAEtape(1);
        }
    });

    // =========================================================================
    // UTILITAIRES & CSRF
    // =========================================================================

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    let csrfToken = '';
    function initCSRF() {
        csrfToken = getCookie('csrftoken') || '';
    }

    async function apiFetch(url, options = {}) {
        options.headers = options.headers || {};
        if (!options.headers['X-CSRFToken'] && csrfToken) {
            options.headers['X-CSRFToken'] = csrfToken;
        }
        options.headers['X-Requested-With'] = 'XMLHttpRequest';
        
        try {
            const res = await fetch(url, options);
            const data = await res.json();
            if (!res.ok) {
                throw new Error(data.erreur || `Erreur serveur (${res.status})`);
            }
            return data;
        } catch (err) {
            console.error('Erreur API:', err);
            throw err;
        }
    }

    // =========================================================================
    // NAVIGATION ET STEPPER
    // =========================================================================

    function allerAEtape(numEtape) {
        if (numEtape < 1 || numEtape > 7) return;

        // Mise à jour de l'état
        state.etapeCourante = numEtape;
        if (numEtape > state.maxEtapeAtteinte) {
            state.maxEtapeAtteinte = numEtape;
        }

        // Affichage du panel correspondant
        document.querySelectorAll('.wizard-panel').forEach(panel => {
            panel.classList.remove('active');
        });
        const currentPanel = document.getElementById(`panel-etape-${numEtape}`);
        if (currentPanel) {
            currentPanel.classList.add('active');
        }

        // Mise à jour visuelle du stepper
        document.querySelectorAll('.stepper-step').forEach(stepBtn => {
            const stepNum = parseInt(stepBtn.dataset.step, 10);
            stepBtn.classList.remove('active', 'completed');
            
            if (stepNum < numEtape) {
                stepBtn.classList.add('completed');
                stepBtn.removeAttribute('disabled');
            } else if (stepNum === numEtape) {
                stepBtn.classList.add('active');
                stepBtn.removeAttribute('disabled');
            } else {
                if (stepNum > state.maxEtapeAtteinte) {
                    stepBtn.setAttribute('disabled', 'true');
                } else {
                    stepBtn.removeAttribute('disabled');
                }
            }
        });

        // Mise à jour des connecteurs
        document.querySelectorAll('.stepper-connector').forEach((conn, idx) => {
            if (idx + 1 < numEtape) {
                conn.classList.add('completed');
            } else {
                conn.classList.remove('completed');
            }
        });

        // Déclencheurs au chargement de chaque étape
        if (numEtape === 3 && state.brouillonId) chargerEtape3();
        if (numEtape === 4 && state.brouillonId) chargerEtape4();
        if (numEtape === 5 && state.brouillonId) chargerEtape5();
        if (numEtape === 6 && state.brouillonId) chargerEtape6();
        if (numEtape === 7 && state.brouillonId) demarrerEtape7();

        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function initStepper() {
        document.querySelectorAll('.stepper-step').forEach(stepBtn => {
            stepBtn.addEventListener('click', () => {
                const stepNum = parseInt(stepBtn.dataset.step, 10);
                if (stepNum <= state.maxEtapeAtteinte) {
                    allerAEtape(stepNum);
                }
            });
        });
    }

    // =========================================================================
    // ÉTAPE 1 : IMPORT EXCEL
    // =========================================================================

    function initEtape1Upload() {
        const dropzone = document.getElementById('dropzone');
        const fileInput = document.getElementById('fichier-excel-input');
        const fileBadge = document.getElementById('file-selected-badge');
        const fileNameSpan = document.getElementById('file-name-text');
        const descInput = document.getElementById('description-phrase-input');
        const btnContinuer1 = document.getElementById('btn-continuer-1');
        const uploadSpinner = document.getElementById('upload-spinner');

        if (!dropzone || !fileInput) return;

        dropzone.addEventListener('click', () => fileInput.click());

        ['dragenter', 'dragover'].forEach(evtName => {
            dropzone.addEventListener(evtName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropzone.classList.add('dragover');
            });
        });

        ['dragleave', 'drop'].forEach(evtName => {
            dropzone.addEventListener(evtName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropzone.classList.remove('dragover');
            });
        });

        dropzone.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files && files.length > 0) {
                selectionnerFichier(files[0]);
            }
        });

        fileInput.addEventListener('change', () => {
            if (fileInput.files && fileInput.files.length > 0) {
                selectionnerFichier(fileInput.files[0]);
            }
        });

        function selectionnerFichier(file) {
            if (!file.name.toLowerCase().endsWith('.xlsx') && !file.name.toLowerCase().endsWith('.xlsm')) {
                alert('Veuillez sélectionner un fichier Excel au format .xlsx');
                return;
            }
            state.fichierSelectionne = file;
            fileNameSpan.textContent = file.name;
            fileBadge.style.display = 'inline-flex';
            btnContinuer1.removeAttribute('disabled');
        }

        btnContinuer1.addEventListener('click', async () => {
            if (!state.fichierSelectionne) return;

            btnContinuer1.disabled = true;
            uploadSpinner.style.display = 'inline-block';

            const formData = new FormData();
            formData.append('fichier_excel', state.fichierSelectionne);
            formData.append('description_phrase', (descInput ? descInput.value.trim() : ''));

            try {
                const res = await apiFetch('/certificats/assistant/api/upload/', {
                    method: 'POST',
                    body: formData
                });

                state.brouillonId = res.brouillon_id;
                state.analyse = res.analyse;
                afficherAnalyseEtape2(res.analyse, res.total_etudiants);
                allerAEtape(2);
            } catch (err) {
                alert(`Erreur d'import : ${err.message}`);
            } finally {
                btnContinuer1.disabled = false;
                uploadSpinner.style.display = 'none';
            }
        });
    }

    // =========================================================================
    // ÉTAPE 2 : CONTRÔLE DE LA LISTE
    // =========================================================================

    function afficherAnalyseEtape2(analyse, total) {
        document.getElementById('stat-total-lignes').textContent = total || analyse.total_lignes;
        document.getElementById('stat-erreurs').textContent = analyse.nb_erreurs;
        document.getElementById('stat-avertissements').textContent = analyse.nb_avertissements;

        const container = document.getElementById('anomalies-list-container');
        container.innerHTML = '';

        const btnContinuer2 = document.getElementById('btn-continuer-2');
        if (btnContinuer2) {
            btnContinuer2.disabled = (analyse.nb_erreurs > 0);
        }

        if (!analyse.anomalies || analyse.anomalies.length === 0) {
            container.innerHTML = `
                <div style="text-align: center; padding: 2.5rem 1rem; color: #10b981;">
                    <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🎉</div>
                    <h3 style="margin: 0 0 0.4rem; font-weight: 700;">Aucune anomalie détectée !</h3>
                    <p style="margin: 0; color: var(--text-muted); font-size: 0.9rem;">
                        Toutes les colonnes obligatoires et les adresses email sont parfaitement conformes.
                    </p>
                </div>
            `;
            return;
        }

        analyse.anomalies.forEach(anom => {
            const item = document.createElement('div');
            item.className = `anomaly-item ${anom.type}`;
            item.id = `item-${anom.id}`;

            const badgeClass = anom.type === 'erreur' ? 'erreur' : 'avertissement';
            const badgeLabel = anom.type === 'erreur' ? 'Erreur' : 'Avertissement';

            let diffHtml = '';
            if (anom.valeur_originale && anom.valeur_suggeree) {
                diffHtml = `
                    <div class="anomaly-diff">
                        <span class="anomaly-val-orig">${anom.valeur_originale}</span>
                        <span>→</span>
                        <span class="anomaly-val-sugg">${anom.valeur_suggeree}</span>
                    </div>
                `;
            }

            item.innerHTML = `
                <div class="anomaly-info">
                    <span class="anomaly-badge ${badgeClass}">${badgeLabel}</span>
                    <div>
                        <div class="anomaly-desc">
                            <strong>Ligne ${anom.ligne} (${anom.champ}) :</strong> ${anom.motif}
                        </div>
                        ${diffHtml}
                    </div>
                </div>
                <div class="anomaly-actions">
                    ${anom.valeur_suggeree ? `
                        <button type="button" class="btn-corriger-un" data-id="${anom.id}" data-val="${anom.valeur_suggeree}" style="padding: 6px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-surface); color: #10b981; font-weight: 600; font-size: 0.8rem; cursor: pointer;">
                            ✓ Accepter
                        </button>
                    ` : ''}
                </div>
            `;

            container.appendChild(item);
        });

        // Listeners boutons accepter
        container.querySelectorAll('.btn-corriger-un').forEach(btn => {
            btn.addEventListener('click', () => {
                appliquerCorrections([{
                    id: btn.dataset.id,
                    action: 'accepter',
                    valeur: btn.dataset.val
                }]);
            });
        });
    }

    async function appliquerCorrections(actions) {
        if (!state.brouillonId) return;

        try {
            const res = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/corrections/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ corrections: actions })
            });

            state.analyse = res.analyse;
            afficherAnalyseEtape2(res.analyse, res.total_etudiants);
        } catch (err) {
            alert(`Erreur d'application des corrections : ${err.message}`);
        }
    }

    function initEtape2Corrections() {
        const btnAccepterTout = document.getElementById('btn-accepter-tout');
        const btnContinuer2 = document.getElementById('btn-continuer-2');
        const btnRetour2 = document.getElementById('btn-retour-2');

        if (btnAccepterTout) {
            btnAccepterTout.addEventListener('click', () => {
                if (!state.analyse || !state.analyse.anomalies) return;
                const actions = state.analyse.anomalies
                    .filter(a => a.valeur_suggeree)
                    .map(a => ({
                        id: a.id,
                        action: 'accepter',
                        valeur: a.valeur_suggeree
                    }));
                if (actions.length > 0) {
                    appliquerCorrections(actions);
                }
            });
        }

        if (btnRetour2) btnRetour2.addEventListener('click', () => allerAEtape(1));
        if (btnContinuer2) btnContinuer2.addEventListener('click', () => allerAEtape(3));
    }

    // =========================================================================
    // ÉTAPE 3 : PROPOSITION FORMATION & COLONNES
    // =========================================================================

    async function chargerEtape3() {
        if (!state.brouillonId) return;

        const loadingBox = document.getElementById('loading-etape-3');
        const formBox = document.getElementById('form-etape-3');
        if (loadingBox) loadingBox.style.display = 'block';
        if (formBox) formBox.style.display = 'none';

        try {
            const data = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/proposer-formation/`);
            const prop = data.proposition;

            document.getElementById('form-nom-input').value = prop.nom || '';
            document.getElementById('form-duree-input').value = prop.duree || '';
            document.getElementById('form-desc-input').value = prop.description || '';
            document.getElementById('form-debut-input').value = prop.date_debut || '';
            document.getElementById('form-fin-input').value = prop.date_fin || '';

            // Colonnes optionnelles trouvées
            const optCols = data.colonnes_optionnelles_trouvees || [];
            const hasNote = optCols.some(c => c.cle === 'note');
            const hasMention = optCols.some(c => c.cle === 'mention');
            const hasDateNaiss = optCols.some(c => c.cle === 'date_naissance');

            const chkNote = document.getElementById('chk-opt-note');
            const chkMention = document.getElementById('chk-opt-mention');
            const chkDateNaiss = document.getElementById('chk-opt-naissance');

            if (chkNote) chkNote.checked = hasNote;
            if (chkMention) chkMention.checked = hasMention;
            if (chkDateNaiss) chkDateNaiss.checked = hasDateNaiss;

            if (loadingBox) loadingBox.style.display = 'none';
            if (formBox) formBox.style.display = 'block';
        } catch (err) {
            alert(`Erreur de proposition IA : ${err.message}`);
        }
    }

    function initEtape3Formation() {
        const btnRetour3 = document.getElementById('btn-retour-3');
        const btnContinuer3 = document.getElementById('btn-continuer-3');

        if (btnRetour3) btnRetour3.addEventListener('click', () => allerAEtape(2));

        if (btnContinuer3) {
            btnContinuer3.addEventListener('click', async () => {
                const nom = document.getElementById('form-nom-input').value.trim();
                if (!nom) {
                    alert('Le nom de la formation est obligatoire.');
                    return;
                }

                btnContinuer3.disabled = true;

                const payload = {
                    nom: nom,
                    duree: document.getElementById('form-duree-input').value.trim(),
                    description: document.getElementById('form-desc-input').value.trim(),
                    date_debut: document.getElementById('form-debut-input').value,
                    date_fin: document.getElementById('form-fin-input').value,
                    activer_note: document.getElementById('chk-opt-note')?.checked || false,
                    activer_mention: document.getElementById('chk-opt-mention')?.checked || false,
                    activer_date_naissance: document.getElementById('chk-opt-naissance')?.checked || false
                };

                try {
                    await apiFetch(`/certificats/assistant/api/${state.brouillonId}/sauvegarder-formation/`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    allerAEtape(4);
                } catch (err) {
                    alert(`Erreur d'enregistrement : ${err.message}`);
                } finally {
                    btnContinuer3.disabled = false;
                }
            });
        }
    }

    // =========================================================================
    // ÉTAPE 4 : CHOIX DU MODÈLE
    // =========================================================================

    async function chargerEtape4() {
        if (!state.brouillonId) return;

        const container = document.getElementById('models-grid-container');
        container.innerHTML = '<div style="text-align:center; padding: 2rem;">Chargement des modèles recommandés...</div>';

        try {
            const data = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/recommander-modeles/`);
            container.innerHTML = '';

            data.modeles.forEach(m => {
                const card = document.createElement('div');
                card.className = `model-card ${m.est_recommande ? 'selected' : ''}`;
                card.dataset.modele = m.nom_modele_html;

                card.innerHTML = `
                    <div class="model-card-header">
                        <span style="font-weight: 700; font-size: 0.8rem; color: #8b5cf6;">Modèle</span>
                        ${m.est_recommande ? '<span class="model-badge-rec">Recommandé</span>' : ''}
                    </div>
                    <div class="model-name">${m.titre}</div>
                    <div class="model-justif">« ${m.justification} »</div>
                    <div class="color-pickers-row">
                        <label class="color-pick-item" title="Couleur principale">
                            <input type="color" class="color-input-swatch color-prim" value="${m.palette_defaut.primaire}">
                            <span>Primaire</span>
                        </label>
                        <label class="color-pick-item" title="Couleur secondaire">
                            <input type="color" class="color-input-swatch color-sec" value="${m.palette_defaut.secondaire}">
                            <span>Bordure</span>
                        </label>
                    </div>
                `;

                card.addEventListener('click', (e) => {
                    if (e.target.tagName.toLowerCase() === 'input') return;
                    document.querySelectorAll('.model-card').forEach(c => c.classList.remove('selected'));
                    card.classList.add('selected');
                    state.modeleChoisi = m.nom_modele_html;
                    state.couleurs.primaire = card.querySelector('.color-prim').value;
                    state.couleurs.secondaire = card.querySelector('.color-sec').value;
                });

                container.appendChild(card);
            });

            // Initialiser le modèle sélectionné
            state.modeleChoisi = data.modeles[0].nom_modele_html;
            state.couleurs = data.modeles[0].palette_defaut;
        } catch (err) {
            alert(`Erreur de chargement des modèles : ${err.message}`);
        }
    }

    function initEtape4Modeles() {
        const btnRetour4 = document.getElementById('btn-retour-4');
        const btnContinuer4 = document.getElementById('btn-continuer-4');

        if (btnRetour4) btnRetour4.addEventListener('click', () => allerAEtape(3));

        if (btnContinuer4) {
            btnContinuer4.addEventListener('click', async () => {
                btnContinuer4.disabled = true;

                const selectedCard = document.querySelector('.model-card.selected');
                const prim = selectedCard ? selectedCard.querySelector('.color-prim').value : state.couleurs.primaire;
                const sec = selectedCard ? selectedCard.querySelector('.color-sec').value : state.couleurs.secondaire;

                const payload = {
                    nom_modele_html: state.modeleChoisi,
                    couleur_primaire: prim,
                    couleur_secondaire: sec
                };

                try {
                    await apiFetch(`/certificats/assistant/api/${state.brouillonId}/choisir-modele/`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    allerAEtape(5);
                } catch (err) {
                    alert(`Erreur lors du choix du modèle : ${err.message}`);
                } finally {
                    btnContinuer4.disabled = false;
                }
            });
        }
    }

    // =========================================================================
    // ÉTAPE 5 : VARIANTES DE CONTENU
    // =========================================================================

    async function chargerEtape5() {
        if (!state.brouillonId) return;

        const container = document.getElementById('variants-grid-container');
        container.innerHTML = '<div style="text-align:center; padding: 2rem;">Génération des 3 variantes textuelles par l’IA...</div>';

        try {
            const data = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/variantes-contenu/`);
            container.innerHTML = '';

            data.variantes.forEach((v, idx) => {
                const card = document.createElement('div');
                card.className = `variant-card ${idx === 0 ? 'selected' : ''}`;
                card.dataset.id = v.id;

                card.innerHTML = `
                    <div class="variant-style-badge">${v.style || `Variante ${idx + 1}`}</div>
                    <div class="variant-title-preview">${v.titre_principal}</div>
                    <p class="variant-text-preview">« ${v.texte_felicitations} »</p>
                `;

                card.addEventListener('click', () => {
                    document.querySelectorAll('.variant-card').forEach(c => c.classList.remove('selected'));
                    card.classList.add('selected');
                    document.getElementById('custom-titre-input').value = v.titre_principal;
                    document.getElementById('custom-intro-input').value = v.texte_intro;
                    document.getElementById('custom-felic-input').value = v.texte_felicitations;
                });

                container.appendChild(card);
            });

            // Pré-remplir les champs avec la 1ère variante
            if (data.variantes.length > 0) {
                const v1 = data.variantes[0];
                document.getElementById('custom-titre-input').value = v1.titre_principal;
                document.getElementById('custom-intro-input').value = v1.texte_intro;
                document.getElementById('custom-felic-input').value = v1.texte_felicitations;
            }
        } catch (err) {
            alert(`Erreur de génération du contenu : ${err.message}`);
        }
    }

    function initEtape5Contenu() {
        const btnRetour5 = document.getElementById('btn-retour-5');
        const btnContinuer5 = document.getElementById('btn-continuer-5');

        if (btnRetour5) btnRetour5.addEventListener('click', () => allerAEtape(4));

        if (btnContinuer5) {
            btnContinuer5.addEventListener('click', async () => {
                btnContinuer5.disabled = true;

                const payload = {
                    titre_principal: document.getElementById('custom-titre-input').value.trim(),
                    texte_intro: document.getElementById('custom-intro-input').value.trim(),
                    texte_felicitations: document.getElementById('custom-felic-input').value.trim()
                };

                try {
                    await apiFetch(`/certificats/assistant/api/${state.brouillonId}/sauvegarder-contenu/`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    allerAEtape(6);
                } catch (err) {
                    alert(`Erreur de sauvegarde des textes : ${err.message}`);
                } finally {
                    btnContinuer5.disabled = false;
                }
            });
        }
    }

    // =========================================================================
    // ÉTAPE 6 : VALIDATION FINALE & SIGNATURE
    // =========================================================================

    let canvasSignature = null;
    let isDrawing = false;

    async function chargerEtape6() {
        if (!state.brouillonId) return;

        const frame = document.getElementById('preview-sheet-frame');
        if (frame) {
            frame.style.opacity = '0.5';
        }

        try {
            const data = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/recapitulatif/`);
            state.recapData = data;
            state.hasSignature = data.has_signature;

            // Mise à jour récapitulatif
            const nomEl = document.getElementById('recap-nom-formation');
            const modEl = document.getElementById('recap-modele');
            const nbEl = document.getElementById('recap-nb-etudiants');
            if (nomEl) nomEl.textContent = data.formation.nom || 'Sans nom';
            if (modEl) modEl.textContent = data.formation.modele || 'Moderne';
            if (nbEl) nbEl.textContent = `${data.total_etudiants} apprenant${data.total_etudiants > 1 ? 's' : ''}`;

            // Bouton de validation dynamique
            const btnValider = document.getElementById('btn-valider-generer');
            if (btnValider) {
                btnValider.innerHTML = `<span>🚀 Valider et générer les ${data.total_etudiants} certificats</span><span>→</span>`;
            }

            // Statut de la signature
            actualiserStatusSignature(data.has_signature, data.signature_url);

            // Création des onglets de test
            const tabsContainer = document.getElementById('preview-tabs-container');
            if (tabsContainer) {
                tabsContainer.innerHTML = '';

                data.apercus.forEach((ap, idx) => {
                    const btn = document.createElement('button');
                    btn.type = 'button';
                    btn.className = `tab-btn ${idx === 0 ? 'active' : ''}`;

                    let icon = '👤';
                    if (ap.type === 'plus_long') icon = '📏';
                    else if (ap.type === 'dernier') icon = '🏁';

                    btn.innerHTML = `<span class="tab-icon">${icon}</span><span>${ap.titre}</span>`;

                    btn.addEventListener('click', () => {
                        tabsContainer.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                        btn.classList.add('active');
                        afficherApercuDansSandbox(ap.html);
                    });

                    tabsContainer.appendChild(btn);
                });
            }

            // Afficher le premier aperçu
            if (data.apercus && data.apercus.length > 0) {
                afficherApercuDansSandbox(data.apercus[0].html);
            }

            if (frame) {
                frame.style.opacity = '1';
            }

            initSignatureCanvas();
        } catch (err) {
            alert(`Erreur de récapitulatif : ${err.message}`);
        }
    }

    function afficherApercuDansSandbox(htmlContent) {
        const iframe = document.getElementById('preview-certificat-iframe');
        if (!iframe) return;

        iframe.srcdoc = htmlContent;
        iframe.onload = () => {
            redimensionnerApercuCertificat();
        };
        setTimeout(redimensionnerApercuCertificat, 60);
    }

    function redimensionnerApercuCertificat() {
        const frame = document.getElementById('preview-sheet-frame');
        const iframe = document.getElementById('preview-certificat-iframe');
        if (!frame || !iframe) return;

        const containerWidth = frame.clientWidth || (frame.parentElement ? frame.parentElement.clientWidth : 0);
        if (!containerWidth) return;

        const baseWidth = 1122.5; // Standard A4 Paysage en px
        const baseHeight = 793.7;
        const scale = containerWidth / baseWidth;

        iframe.style.width = `${baseWidth}px`;
        iframe.style.height = `${baseHeight}px`;
        iframe.style.transform = `scale(${scale})`;
        iframe.style.transformOrigin = '0 0';

        frame.style.height = `${Math.round(baseHeight * scale)}px`;
    }

    window.addEventListener('resize', () => {
        if (state.etapeCourante === 6) {
            redimensionnerApercuCertificat();
        }
    });

    function actualiserStatusSignature(hasSig, url) {
        state.hasSignature = hasSig;
        const alertBox = document.getElementById('signature-alert-box');
        const previewBox = document.getElementById('signature-preview-img-box');
        const imgEl = document.getElementById('signature-preview-img');
        const drawingSection = document.getElementById('sig-drawing-section');
        const statusBadge = document.getElementById('sig-status-badge');

        if (hasSig) {
            if (alertBox) alertBox.style.display = 'none';
            if (previewBox) {
                previewBox.style.display = 'block';
                if (url && imgEl) imgEl.src = url;
            }
            if (drawingSection) drawingSection.style.display = 'none';
            if (statusBadge) {
                statusBadge.className = 'sig-status-badge valid';
                statusBadge.textContent = '✓ Active';
            }
        } else {
            if (alertBox) alertBox.style.display = 'flex';
            if (previewBox) previewBox.style.display = 'none';
            if (drawingSection) drawingSection.style.display = 'block';
            if (statusBadge) {
                statusBadge.className = 'sig-status-badge required';
                statusBadge.textContent = 'Requise';
            }
        }
    }

    function initSignatureCanvas() {
        canvasSignature = document.getElementById('signature-canvas');
        if (!canvasSignature) return;

        const ctx = canvasSignature.getContext('2d');
        ctx.strokeStyle = '#0f172a';
        ctx.lineWidth = 2.5;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';

        const hint = document.getElementById('sig-canvas-hint');

        function startPosition(e) {
            isDrawing = true;
            if (hint) hint.style.opacity = '0';
            draw(e);
        }

        function endPosition() {
            isDrawing = false;
            ctx.beginPath();
        }

        function draw(e) {
            if (!isDrawing) return;
            const rect = canvasSignature.getBoundingClientRect();
            const clientX = e.clientX || (e.touches && e.touches[0].clientX);
            const clientY = e.clientY || (e.touches && e.touches[0].clientY);
            const x = (clientX - rect.left) * (canvasSignature.width / rect.width);
            const y = (clientY - rect.top) * (canvasSignature.height / rect.height);

            ctx.lineTo(x, y);
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(x, y);
        }

        canvasSignature.addEventListener('mousedown', startPosition);
        canvasSignature.addEventListener('mouseup', endPosition);
        canvasSignature.addEventListener('mousemove', draw);

        canvasSignature.addEventListener('touchstart', (e) => { e.preventDefault(); startPosition(e); });
        canvasSignature.addEventListener('touchend', (e) => { e.preventDefault(); endPosition(); });
        canvasSignature.addEventListener('touchmove', (e) => { e.preventDefault(); draw(e); });

        const btnClear = document.getElementById('btn-clear-signature');
        if (btnClear) {
            btnClear.onclick = () => {
                ctx.clearRect(0, 0, canvasSignature.width, canvasSignature.height);
                if (hint) hint.style.opacity = '1';
            };
        }

        const btnSaveCanvas = document.getElementById('btn-save-canvas-signature');
        if (btnSaveCanvas) {
            btnSaveCanvas.onclick = async () => {
                btnSaveCanvas.disabled = true;
                btnSaveCanvas.textContent = 'Validation...';
                try {
                    const dataUrl = canvasSignature.toDataURL('image/png');
                    await televerserSignature({ signature_base64: dataUrl });
                } finally {
                    btnSaveCanvas.disabled = false;
                    btnSaveCanvas.textContent = 'Valider le tracé';
                }
            };
        }

        const fileInputSig = document.getElementById('signature-file-input');
        if (fileInputSig) {
            fileInputSig.onchange = async () => {
                if (fileInputSig.files && fileInputSig.files.length > 0) {
                    const fd = new FormData();
                    fd.append('signature_fichier', fileInputSig.files[0]);
                    await televerserSignatureFormData(fd);
                }
            };
        }

        const btnReplace = document.getElementById('btn-sig-replace');
        if (btnReplace) {
            btnReplace.onclick = () => {
                const drawingSection = document.getElementById('sig-drawing-section');
                const previewBox = document.getElementById('signature-preview-img-box');
                if (drawingSection) drawingSection.style.display = 'block';
                if (previewBox) previewBox.style.display = 'none';
            };
        }
    }

    async function televerserSignature(payload) {
        try {
            const res = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/signature/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            actualiserStatusSignature(true, res.signature_url);
        } catch (err) {
            alert(`Erreur d'enregistrement : ${err.message}`);
        }
    }

    async function televerserSignatureFormData(formData) {
        try {
            const res = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/signature/`, {
                method: 'POST',
                body: formData
            });
            actualiserStatusSignature(true, res.signature_url);
        } catch (err) {
            alert(`Erreur de téléversement : ${err.message}`);
        }
    }

    function initEtape6Validation() {
        const btnRetour6 = document.getElementById('btn-retour-6');
        const btnValiderGenerer = document.getElementById('btn-valider-generer');

        if (btnRetour6) btnRetour6.addEventListener('click', () => allerAEtape(5));

        if (btnValiderGenerer) {
            btnValiderGenerer.addEventListener('click', async () => {
                if (!state.hasSignature) {
                    alert('Attention : la signature du formateur est obligatoire pour valider et créer les certificats.');
                    return;
                }

                btnValiderGenerer.disabled = true;

                try {
                    const res = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/valider-et-creer/`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({})
                    });
                    allerAEtape(7);
                } catch (err) {
                    alert(`Erreur de validation : ${err.message}`);
                } finally {
                    btnValiderGenerer.disabled = false;
                }
            });
        }
    }

    // =========================================================================
    // ÉTAPE 7 : GÉNÉRATION PROGRESSIVE & LIVRAISON
    // =========================================================================

    async function demarrerEtape7() {
        if (!state.brouillonId) return;

        const progressFill = document.getElementById('progress-bar-fill');
        const progressText = document.getElementById('progress-percent-text');
        const progressCount = document.getElementById('progress-count-text');
        const deliveryActions = document.getElementById('delivery-actions-box');

        if (deliveryActions) deliveryActions.style.display = 'none';

        let termine = false;
        while (!termine) {
            try {
                const res = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/generer-batch/`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({})
                });

                if (progressFill) progressFill.style.width = `${res.pourcentage}%`;
                if (progressText) progressText.textContent = `${res.pourcentage}%`;
                if (progressCount) progressCount.textContent = `${res.generes} / ${res.total} certificats générés`;

                if (res.termine) {
                    termine = true;
                    if (deliveryActions) deliveryActions.style.display = 'grid';
                    configurerLiensLivraison(res.formation_id);
                } else {
                    // Petite pause de 400ms pour fluidité visuelle
                    await new Promise(r => setTimeout(r, 400));
                }
            } catch (err) {
                console.error('Erreur lot génération :', err);
                alert(`Erreur de génération progressive : ${err.message}`);
                break;
            }
        }
    }

    function configurerLiensLivraison(formationId) {
        const linkZip = document.getElementById('btn-download-zip');
        const linkMerged = document.getElementById('btn-download-merged');
        const linkDashboard = document.getElementById('btn-go-dashboard');

        if (linkZip && formationId) linkZip.href = `/certificats/${formationId}/telecharger-zip/`;
        if (linkMerged && formationId) linkMerged.href = `/certificats/${formationId}/telecharger-pdf-fusionne/`;
        if (linkDashboard && formationId) linkDashboard.href = `/certificats/${formationId}/`;
    }

    function initEtape7Generation() {
        const btnTestEmail = document.getElementById('btn-envoyer-email-test');
        if (btnTestEmail) {
            btnTestEmail.addEventListener('click', async () => {
                btnTestEmail.disabled = true;
                btnTestEmail.textContent = 'Envoi en cours...';

                try {
                    const res = await apiFetch(`/certificats/assistant/api/${state.brouillonId}/email-test/`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({})
                    });
                    alert(res.message || 'Email de test envoyé avec succès !');
                } catch (err) {
                    alert(`Échec de l'envoi test : ${err.message}`);
                } finally {
                    btnTestEmail.disabled = false;
                    btnTestEmail.textContent = '✉️ Envoyer un certificat test';
                }
            });
        }
    }

})();
