/**
 * CVPro — Moteur de traduction global (i18n)
 * Permet de basculer instantanément tout le site entre Français et Anglais.
 */

(function () {
    const TRANSLATIONS = {
        // ── Sidebar & Navigation Globale ──
        "Tableau de bord": "Dashboard",
        "Curriculum vitae": "Resumes / CVs",
        "Certificats": "Certificates",
        "Lettres de motivation": "Cover Letters",
        "Offres d'emploi": "Job Offers",
        "Candidatures": "Applications",
        "Nouveau": "New",
        "Mon Profil": "My Profile",
        "Se déconnecter": "Log Out",
        "Paramètres": "Settings",
        "Paramètres complets": "Full Settings",
        "Tableau de bord": "Dashboard",
        "Curriculum vitae": "Curriculum Vitae",
        "Certificats": "Certificates",
        "Formations & certificats": "Trainings & Certificates",
        "Lettres de motivation": "Cover Letters",
        "Offres d'emploi": "Job Offers",
        "Candidatures": "Applications",
        "Créer un nouveau CV": "Create a new CV",
        "Accueil": "Home",
        "Mes CV": "My CVs",
        "Nouveau CV": "New CV",
        "Diplômes": "Diplomas",
        "Menu": "Menu",
        "En ligne": "Online",
        "Mes Informations": "My Information",

        // ── Tableau de bord ──
        "Bonjour": "Hello",
        "Bienvenue sur votre espace de création. Concevez des CV professionnels haute fidélité, personnalisez vos modèles et exportez des documents prêts pour vos candidatures.":
            "Welcome to your creation space. Design high-fidelity professional resumes, customize your templates, and export documents ready for your applications.",
        "Tableau de bord Admin": "Admin Dashboard",
        "Modèles de CV": "CV Templates",
        "CVs enregistrés dans votre espace": "Resumes saved in your workspace",
        "Prêts au partage": "Ready to share",
        "CVs Publiés": "Published Resumes",
        "Accessibles en ligne et partageables": "Accessible online and shareable",
        "Exports HD": "HD Exports",
        "Téléchargements PDF": "PDF Downloads",
        "Fichiers PDF vectoriels générés": "Generated vector PDF files",
        "Audience": "Audience",
        "Total Vues": "Total Views",
        "Consultations de vos CV publics": "Views of your public resumes",
        "🚀 Comment créer votre CV en 3 étapes": "🚀 How to create your CV in 3 steps",
        "Comment créer votre CV en 3 étapes": "How to create your CV in 3 steps",
        "Guide rapide": "Quick guide",
        "Choisissez votre Modèle": "Choose your Template",
        "Explorez plus de 32 designs modernes et professionnels adaptés à chaque secteur.": "Explore over 32 modern and professional designs tailored to every industry.",
        "Renseignez vos Informations": "Fill in your Information",
        "Ajoutez vos expériences, formations, compétences et personnalisez le style en direct.": "Add your experiences, education, skills, and customize styling in real time.",
        "Téléchargez votre PDF": "Download your PDF",
        "Exportez en haute définition aux standards des recruteurs internationaux.": "Export in high definition according to international recruiter standards.",
        "Voir tous mes CV": "View all my CVs",
        "Accès Rapide": "Quick Access",
        "Galerie des 32 modèles": "Gallery of 32 templates",
        "Gérer tous mes CV": "Manage all my CVs",
        "Éditer": "Edit",
        "Aperçu rapide": "Quick preview",
        "CV sans titre": "Untitled CV",
        "Bienvenue sur votre espace de pilotage central. Concevez des CV professionnels haute fidélité, pilotez vos sessions de formation et générez des certificats officiels sécurisés.":
            "Welcome to your central workspace. Create high-fidelity professional resumes, manage training sessions, and generate official secure certificates.",
        "Créer un CV": "Create a CV",
        "Nouvelle Formation": "New Training",
        "Total Curriculum Vitae": "Total Resumes",
        "Modèles enregistrés et prêts à l'export": "Saved templates ready to export",
        "Sessions de Formation": "Training Sessions",
        "Formations actives et certifiantes": "Active and certifying trainings",
        "Certificats & Diplômes Délivrés": "Issued Certificates & Diplomas",
        "Documents officiels vérifiables par QR code": "Official verifiable documents with QR code",
        "Total Vues & Téléchargements": "Total Views & Downloads",
        "Audience cumulée sur vos CV publics": "Cumulative audience on your public CVs",
        "Mes CV Récents": "My Recent Resumes",
        "Voir tous": "View all",
        "Aucun CV créé pour le moment": "No CV created yet",
        "Créer mon premier CV": "Create my first CV",
        "Dernières Formations": "Recent Trainings",
        "Aucune formation créée": "No training created yet",
        "Créer une formation": "Create a training",
        "Derniers Certificats Générés": "Latest Generated Certificates",
        "Aucun certificat généré pour le moment": "No certificate generated yet",
        "Gérer": "Manage",
        "Éditeur": "Editor",
        "Éditer": "Edit",
        "Voir": "View",
        "Modifier": "Edit",
        "Supprimer": "Delete",
        "Guide de démarrage rapide": "Quick Start Guide",
        "Choisissez parmi plus de 20 designs élégants adaptés aux recruteurs.": "Choose from over 20 sleek designs tailored for recruiters.",
        "Renseignez votre parcours, compétences et coordonnées en temps réel.": "Fill in your background, skills, and contact information in real-time.",
        "Téléchargez en PDF haute qualité ou partagez un lien public sécurisé.": "Download high-quality PDF or share a secure public link.",

        // ── Badges & Statuts ──
        "Brouillon": "Draft",
        "Publié": "Published",
        "Archivé": "Archived",
        "Délivré": "Delivered",
        "Public": "Public",
        "Privé": "Private",
        "Mis à jour": "Updated",
        "Dernière MAJ": "Last Updated",
        "Vues": "Views",
        "Téléchargements": "Downloads",

        // ── Éditeur de CV (Top Bar & Outils) ──
        "Éditeur visuel": "Visual Editor",
        "Annuler (Ctrl+Z)": "Undo (Ctrl+Z)",
        "Rétablir (Ctrl+Y)": "Redo (Ctrl+Y)",
        "Changer la langue du CV": "Change CV language",
        "Langue du document": "Document Language",
        "Français": "French",
        "English": "English",
        "Anglais": "English",
        "Plus d'options": "More options",
        "Aperçu plein écran": "Full-screen preview",
        "Imprimer le CV": "Print CV",
        "Copier le lien public": "Copy public link",
        "Paramètres du CV": "CV Settings",
        "Supprimer ce CV": "Delete this CV",
        "Action irréversible": "Irreversible action",
        "Télécharger": "Download",
        "Télécharger le PDF": "Download PDF",
        "Téléchargement direct instantané": "Instant direct download",
        "Page d'impression & export": "Print & export page",
        "Aperçu A4 haute définition": "High-definition A4 preview",
        "Enregistré": "Saved",
        "Enregistrement...": "Saving...",
        "Toutes les modifications sont à jour": "All changes up to date",
        "Modifications non enregistrées...": "Unsaved changes...",

        // ── Barres d'outils flottantes (Panels) ──
        "Couleur": "Color",
        "Couleur principale": "Primary Color",
        "Couleur des Textes (Thème)": "Theme Text Color",
        "Couleur de la Page (Fond)": "Page Color (Background)",
        "Couleur du Bandeau (En-tête/Côté)": "Header / Sidebar Color",
        "Couleur personnalisée": "Custom Color",
        "Fond personnalisé": "Custom Background",
        "En-tête personnalisé": "Custom Header",
        "Modèle": "Template",
        "Choisir un modèle": "Choose a template",
        "Police": "Font",
        "Police d'écriture": "Font Family",
        "Toutes": "All",
        "Modernes Sans": "Modern Sans",
        "Élégantes Serif": "Elegant Serif",
        "Rechercher une police": "Search a font",
        "Texte": "Text",
        "Taille globale": "Global Size",
        "Taille": "Size",
        "Taille du texte": "Text Size",
        "Interligne": "Line Spacing",
        "Hauteur de ligne": "Line Height",
        "Espacement paragraphes": "Paragraph Spacing",
        "Paragraphes": "Paragraphs",
        "Mise en page": "Layout",
        "Marges & photo": "Margins & Photo",
        "Marges": "Margins",
        "Haut": "Top",
        "Bas": "Bottom",
        "Gauche": "Left",
        "Droite": "Right",
        "Photo de profil": "Profile Photo",
        "Afficher la photo": "Show photo",
        "Taille photo": "Photo size",
        "Normale": "Normal",
        "Petite": "Small",
        "Grande": "Large",
        "Forme": "Shape",
        "Cercle": "Circle",
        "Arrondi": "Rounded",
        "Carré": "Square",
        "Exporter": "Export",
        "Format A4, haute qualité": "A4 format, high quality",
        "Copier le lien": "Copy link",
        "Partager votre CV en ligne": "Share your CV online",

        // ── Formulaire d'édition de CV (Sections & Champs) ──
        "Informations personnelles": "Personal Information",
        "Prénom": "First Name",
        "Nom": "Last Name",
        "Titre du poste recherché": "Target Job Title",
        "Email": "Email",
        "Email professionnel": "Professional Email",
        "Téléphone": "Phone",
        "Numéro de téléphone": "Phone Number",
        "Date de naissance": "Date of Birth",
        "Lieu de naissance": "Place of Birth",
        "Nationalité": "Nationality",
        "Permis de conduire": "Driver's License",
        "État civil": "Marital Status",
        "Célibataire": "Single",
        "Marié(e)": "Married",
        "Pacsé(e)": "Civil Union",
        "Divorcé(e)": "Divorced",
        "Veuf/Veuve": "Widowed",
        "Non renseigné": "Not specified",
        "Adresse": "Address",
        "Adresse postale": "Postal Address",
        "Ville": "City",
        "Code postal": "Postal Code",
        "Pays": "Country",
        "Photo": "Photo",
        "📷 Ajouter": "📷 Add",
        "Changer la photo": "Change photo",
        "Supprimer la photo": "Remove photo",
        "Forme du cadre de photo": "Photo frame shape",
        "Rond / Doux": "Round / Soft",
        "Profil LinkedIn": "LinkedIn Profile",
        "Site Web / Portfolio": "Website / Portfolio",
        "Site Web / Portfolio personnel": "Personal Website / Portfolio",
        "Description personnelle / Résumé": "Personal Summary / Bio",
        "Description personnelle": "Personal Summary",
        "Description": "Description",
        "Expériences professionnelles": "Work Experience",
        "Formations & Diplômes": "Education & Degrees",
        "Formations": "Education",
        "Compétences": "Skills",
        "Compétences clés": "Key Skills",
        "Langues": "Languages",
        "Centres d'intérêt": "Interests & Hobbies",
        "Réseaux sociaux": "Social Networks",
        "Ajouter une section": "Add a Section",
        "Ajouter un élément": "Add an Item",
        "Poste / Diplôme": "Role / Degree",
        "Entreprise / École": "Company / School",
        "Date début": "Start Date",
        "Date fin": "End Date",
        "Poste actuel / En cours": "Current Role / In Progress",
        "Présent": "Present",
        "Lieu": "Location",
        "Missions et réalisations": "Missions & Achievements",
        "Suggestions de l'IA": "AI Suggestions",
        "✨ Suggestions de l'IA": "✨ AI Suggestions",
        "Améliorer avec l'IA": "Improve with AI",
        "Générer avec l'IA": "Generate with AI",
        "Score du CV": "Resume Score",

        // ── Page Modifier CV & Paramètres ──
        "Titre & Objectif Professionnel": "Title & Career Goal",
        "Définissez l'intitulé de votre CV et le poste visé": "Define your resume title and target job",
        "Titre du document": "Document Title",
        "Poste recherché / Titre de profil": "Target Job / Profile Title",
        "Vos coordonnées de contact et informations d'état civil": "Your contact details and civil status",
        "Adresse & Localisation": "Address & Location",
        "Indiquez votre lieu de résidence pour les recruteurs": "Indicate your location for recruiters",
        "Présence en Ligne & Liens Web": "Online Presence & Web Links",
        "Connectez vos profils professionnels et portfolio": "Connect your professional profiles and portfolio",
        "Statut & Visibilité": "Status & Visibility",
        "Gérez la diffusion de votre CV": "Manage your CV publishing",
        "Statut du CV": "CV Status",
        "Rendre public": "Make Public",
        "Permet de partager ce CV via un lien direct consultable sans connexion.": "Allows sharing this CV via a direct link viewable without login.",
        "Langue principale": "Primary Language",
        "Photo & Silhouette": "Photo & Silhouette",
        "Format et apparence de votre portrait": "Format and appearance of your portrait",
        "Modèle Actif": "Active Template",
        "Sélectionnez le template de présentation": "Select the presentation template",
        "Actif": "Active",
        "Éditeur Visuel Interactif": "Interactive Visual Editor",
        "Ajoutez vos expériences professionnelles, diplômes, compétences techniques et hobbies avec glisser-déposer en temps réel.": "Add your work experiences, degrees, technical skills and hobbies with real-time drag-and-drop.",
        "Ouvrir dans l'éditeur visuel": "Open in visual editor",
        "Enregistrer les modifications": "Save changes",
        "Enregistrer & Ouvrir l'éditeur": "Save & Open editor",

        // ── Modales et Confirmations ──
        "Annuler": "Cancel",
        "Enregistrer": "Save",
        "Supprimer ce CV ?": "Delete this CV?",
        "Oui, supprimer définitivement": "Yes, permanently delete",
        "Êtes-vous certain de vouloir supprimer définitivement": "Are you sure you want to permanently delete",
        "Cette action est irréversible et supprimera toutes les sections associées.": "This action is irreversible and will delete all associated sections.",

        // ── En-têtes des modèles de CV (CV Preview & Export) ──
        "PROFIL PROFESSIONNEL": "PROFESSIONAL PROFILE",
        "PARCOURS & RÉALISATIONS": "CAREER & ACHIEVEMENTS",
        "EXPÉRIENCES": "EXPERIENCE",
        "EXPÉRIENCE PROFESSIONNELLE": "WORK EXPERIENCE",
        "ÉDUCATION & FORMATION": "EDUCATION & TRAINING",
        "DIPLÔMES & FORMATIONS": "DEGREES & EDUCATION",
        "COMPÉTENCES & EXPERTISE": "SKILLS & EXPERTISE",
        "LANGUES MAÎTRISÉES": "LANGUAGES",
        "CENTRES D'INTÉRÊT & PASSIONS": "INTERESTS & HOBBIES",
        "COORDONNÉES": "CONTACT DETAILS",
        "CONTACT": "CONTACT",
        "RÉFÉRENCES": "REFERENCES",

        // ── Certificats & Gestion des Formations ──
        "Mes Formations": "My Trainings",
        "Espace de Pilotage": "Management Workspace",
        "Module Certifiant": "Certifying Module",
        "Design & Modèle": "Design & Template",
        "Design du Certificat": "Certificate Design",
        "Import Participants": "Import Participants",
        "Export & Diffusion": "Export & Sharing",
        "Prêt à générer": "Ready to generate",
        "Modèle Actuel": "Current Template",
        "Changer de modèle": "Change template",
        "Personnaliser": "Customize",
        "Import Étudiants & Génération": "Student Import & Generation",
        "Glissez-déposez votre fichier Excel ici": "Drag and drop your Excel file here",
        "ou cliquez pour sélectionner sur votre ordinateur": "or click to select from your computer",
        "Changer": "Change",
        "Importer et Générer les Certificats": "Import and Generate Certificates",
        "Génération des certificats en cours...": "Generating certificates...",
        "Certificats Générés": "Generated Certificates",
        "Régénérer": "Regenerate",
        "Envoyer Emails": "Send Emails",
        "PDF Fusionné": "Merged PDF",
        "Filtrer par nom, prénom ou email...": "Filter by first name, last name or email...",
        "Participant": "Participant",
        "Statut Envoi": "Delivery Status",
        "Aperçu": "Preview",
        "Action": "Action",
        "Voir le PDF": "View PDF",
        "En attente": "Pending",
        "Envoyé": "Sent",
        "Aucun certificat généré pour l'instant": "No certificate generated yet",
        "Importez votre fichier Excel ci-dessus contenant les participants pour générer instantanément l'ensemble de leurs certificats avec QR code vérifiable.":
            "Import your Excel file above containing the participants to instantly generate all their certificates with verifiable QR codes.",
        "1. Choisir le design": "1. Choose design",
        "2. Uploader l'Excel (.xlsx)": "2. Upload Excel (.xlsx)",
        "3. Télécharger ou envoyer": "3. Download or send",
        "Aperçu du Certificat": "Certificate Preview",

        // ── Modale Mon Profil ──
        "Mes Informations Personnelles": "My Personal Information",
        "Modifier mon profil": "Edit Profile",
        "Nom d'utilisateur": "Username",
        "Adresse Email": "Email Address",
        "Membre depuis": "Member since",
        "Dernière connexion": "Last login",
        "Compte Actif": "Active Account",
        "Fermer": "Close",

        // ── Détail CV ──
        "Mes CV": "My CVs",
        "Profil Professionnel": "Professional Profile",
        "Coordonnées": "Contact Details",
        "Informations Personnelles": "Personal Information",
        "Compétences": "Skills",
        "Langues": "Languages",
        "Centres d'intérêt": "Interests",
        "Date de naissance": "Date of Birth",
        "Lieu de naissance": "Place of Birth",
        "Nationalité": "Nationality",
        "État civil": "Marital Status",
        "Permis": "License",
        "Site Web": "Website",
        "Ouvrir l'éditeur": "Open Editor",
        "Ce CV ne contient pas encore de sections": "This CV doesn't have any sections yet",
        "Ouvrez l'éditeur visuel pour ajouter vos expériences, formations, compétences et plus encore.":
            "Open the visual editor to add your experiences, training, skills and more.",
        "Aucun élément dans cette section": "No items in this section",
        "Présent": "Present",
        "Profil": "Profile",
        "Portfolio": "Portfolio",

        // ── Dashboard & Guide ──
        "Comment démarrer efficacement": "Getting Started Effectively",
        "Configurez une Formation": "Set Up a Training",
        "Définissez le nom et la date de la session, puis personnalisez votre certificat avec sceau, signature et filigrane.":
            "Define the session name and date, then customize your certificate with seal, signature and watermark.",
        "Générez & Validez en masse": "Generate & Validate in Bulk",
        "Importez vos apprenants et générez des attestations sécurisées téléchargeables en ZIP ou vérifiables par QR code.":
            "Import your learners and generate secure certificates downloadable as ZIP or verifiable by QR code.",
        "Formations": "Trainings",
        "Tous voir": "View all",
        "Toutes voir": "View all",
        "Consulter": "View",
        "Créée le": "Created on",
        "Certificats délivrés": "Delivered Certificates",
        "Aucune formation créée": "No training created",
        "Aucun certificat émis pour l'instant": "No certificate issued yet",
        "Créez une session pour délivrer vos diplômes": "Create a session to deliver your diplomas",
        "Programmes et promotions d'étudiants": "Student programs and cohorts",
        "Diplômes générés avec numéro de série": "Diplomas generated with serial number",
        "Dernières Formations": "Recent Trainings",
        "Derniers Certificats Générés": "Latest Generated Certificates",
        "Mes CV Récents": "My Recent CVs",
        "Créer mon premier CV": "Create my first CV",
        "Certificats Délivrés": "Delivered Certificates",
        "Vues & Téléchargements": "Views & Downloads",
        "Sessions de Formation": "Training Sessions",
        "Sessions actives": "Active sessions",
        "Sécurisés": "Secured",
        "Créez & Personnalisez votre CV": "Create & Customize your CV"
    };

    // Créer la table inversée pour retour en français
    const REVERSE_TRANSLATIONS = {};
    for (const [fr, en] of Object.entries(TRANSLATIONS)) {
        REVERSE_TRANSLATIONS[en] = fr;
    }

    // Récupérer la langue active
    function getActiveLanguage() {
        return localStorage.getItem('valora_site_lang') || 'fr';
    }

    // Sauvegarder la langue active
    function setLanguage(lang) {
        if (lang !== 'fr' && lang !== 'en') lang = 'fr';
        localStorage.setItem('valora_site_lang', lang);
        document.cookie = "django_language=" + lang + ";path=/;max-age=" + (365 * 24 * 3600);
        document.cookie = "site_lang=" + lang + ";path=/;max-age=" + (365 * 24 * 3600);
        applyTranslations(lang);
        updateLanguageSwitchers(lang);
    }

    // Traduire un texte exact
    function translateText(text, lang) {
        if (!text) return text;
        const trimmed = text.trim();
        if (lang === 'en') {
            if (TRANSLATIONS[trimmed]) {
                return text.replace(trimmed, TRANSLATIONS[trimmed]);
            }
        } else if (lang === 'fr') {
            if (REVERSE_TRANSLATIONS[trimmed]) {
                return text.replace(trimmed, REVERSE_TRANSLATIONS[trimmed]);
            }
        }
        return text;
    }

    // Parcourir récursivement les nœuds de texte du DOM
    function translateNode(node, lang) {
        if (node.nodeType === Node.TEXT_NODE) {
            const raw = node.nodeValue;
            if (!raw || !raw.trim()) return;

            const trimmed = raw.trim();
            if (lang === 'en') {
                if (TRANSLATIONS[trimmed]) {
                    if (!node._origText) node._origText = raw;
                    node.nodeValue = raw.replace(trimmed, TRANSLATIONS[trimmed]);
                } else if (/^Bonjour,?\s+(.*?)\s*👋?$/i.test(trimmed)) {
                    if (!node._origText) node._origText = raw;
                    const m = trimmed.match(/^Bonjour,?\s+(.*?)\s*👋?$/i);
                    node.nodeValue = raw.replace(trimmed, `Hello, ${m[1]} 👋`);
                } else if (/^Modifi[ée] le\s+(.*)$/i.test(trimmed)) {
                    if (!node._origText) node._origText = raw;
                    const m = trimmed.match(/^Modifi[ée] le\s+(.*)$/i);
                    node.nodeValue = raw.replace(trimmed, `Updated on ${m[1]}`);
                } else if (/^(\d+)\s+CVs?$/i.test(trimmed)) {
                    if (!node._origText) node._origText = raw;
                    const m = trimmed.match(/^(\d+)\s+CVs?$/i);
                    node.nodeValue = raw.replace(trimmed, `${m[1]} Resume${m[1] > 1 ? 's' : ''}`);
                }
            } else if (lang === 'fr') {
                if (node._origText) {
                    node.nodeValue = node._origText;
                } else if (REVERSE_TRANSLATIONS[trimmed]) {
                    node.nodeValue = raw.replace(trimmed, REVERSE_TRANSLATIONS[trimmed]);
                }
            }
        } else if (node.nodeType === Node.ELEMENT_NODE) {
            // Ignorer les blocs de code, scripts et styles
            const tag = node.tagName.toLowerCase();
            if (tag === 'script' || tag === 'style' || tag === 'noscript' || tag === 'code' || tag === 'pre') return;

            // Traduire les placeholders
            if (node.placeholder) {
                const tr = translateText(node.placeholder, lang);
                if (tr !== node.placeholder) {
                    if (!node._origPlaceholder) node._origPlaceholder = node.placeholder;
                    node.placeholder = (lang === 'fr' && node._origPlaceholder) ? node._origPlaceholder : tr;
                }
            }

            // Traduire les titres (title)
            if (node.title) {
                const tr = translateText(node.title, lang);
                if (tr !== node.title) {
                    if (!node._origTitle) node._origTitle = node.title;
                    node.title = (lang === 'fr' && node._origTitle) ? node._origTitle : tr;
                }
            }

            for (let child of node.childNodes) {
                translateNode(child, lang);
            }
        }
    }

    // Appliquer les traductions à tout le document
    function applyTranslations(lang) {
        document.documentElement.lang = lang;
        translateNode(document.body, lang);
    }

    // Mettre à jour les sélecteurs de langue visibles dans la page
    function updateLanguageSwitchers(lang) {
        // Switchers dans la sidebar
        document.querySelectorAll('.site-lang-btn').forEach(btn => {
            if (btn.dataset.lang === lang) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });

        // Dropdown top-bar de l'éditeur
        const codeEl = document.getElementById('current-lang-code');
        if (codeEl) {
            codeEl.textContent = lang.toUpperCase();
        }

        document.querySelectorAll('#lang-menu .tmd-item').forEach(item => {
            const isTarget = item.getAttribute('onclick') && item.getAttribute('onclick').includes("'" + lang + "'");
            if (isTarget) {
                item.classList.add('active');
            } else {
                item.classList.remove('active');
            }
        });
    }

    // Fonction globale pour changer la langue du site
    window.setSiteLanguage = function (lang) {
        setLanguage(lang);
        if (typeof showToast === 'function') {
            showToast(lang === 'en' ? '✓ Language: English' : '✓ Langue : Français');
        }
    };

    // Initialisation au chargement de la page
    function initI18n() {
        const lang = getActiveLanguage();
        if (lang === 'en') {
            applyTranslations('en');
        }
        updateLanguageSwitchers(lang);

        // Observer les ajouts dynamiques (modales, popups, etc.)
        const observer = new MutationObserver((mutations) => {
            const currentLang = getActiveLanguage();
            if (currentLang === 'en') {
                for (const mutation of mutations) {
                    for (const addedNode of mutation.addedNodes) {
                        translateNode(addedNode, 'en');
                    }
                }
            }
        });

        observer.observe(document.body, { childList: true, subtree: true });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initI18n);
    } else {
        initI18n();
    }
})();
