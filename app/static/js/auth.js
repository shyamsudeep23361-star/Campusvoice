import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.0/firebase-app.js";
import {
    getAuth,
    createUserWithEmailAndPassword,
    signInWithEmailAndPassword,
    signOut,
    onAuthStateChanged
} from "https://www.gstatic.com/firebasejs/11.0.0/firebase-auth.js";
import { firebaseConfig } from "./firebase-config.js";

const AUTH_ERROR_MESSAGES = {
    "auth/email-already-in-use": "An account with this email already exists.",
    "auth/invalid-email": "Please enter a valid email address.",
    "auth/weak-password": "Password must be at least 6 characters long.",
    "auth/invalid-credential": "Invalid email or password.",
    "auth/user-not-found": "No account found with this email.",
    "auth/wrong-password": "Incorrect password.",
    "auth/too-many-requests": "Too many attempts. Please try again later.",
    "auth/network-request-failed": "Network error. Please check your connection."
};

function formatAuthError(error) {
    if (error && error.code && AUTH_ERROR_MESSAGES[error.code]) {
        return AUTH_ERROR_MESSAGES[error.code];
    }
    return error?.message || "Authentication failed. Please try again.";
}

function isConfigPlaceholder() {
    return !firebaseConfig.apiKey || firebaseConfig.apiKey.startsWith("YOUR_");
}

let auth = null;

function setFeedback(el, message, type = "") {
    if (!el) return;
    el.textContent = message;
    el.className = "auth-feedback";
    if (type) el.classList.add(type);
}

async function verifyTokenWithBackend(user, backendStatusEl) {
    try {
        const idToken = await user.getIdToken();
        const response = await fetch("/api/auth/me", {
            method: "GET",
            headers: {
                Authorization: `Bearer ${idToken}`
            }
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.message || `HTTP ${response.status}`);
        }
        setFeedback(
            backendStatusEl,
            `Backend verified: ${data.email} (uid: ${data.uid})`,
            "ok"
        );
    } catch (err) {
        setFeedback(backendStatusEl, `Backend verification failed: ${err.message}`, "error");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const emailInput = document.getElementById("auth-email");
    const passwordInput = document.getElementById("auth-password");
    const registerBtn = document.getElementById("register-btn");
    const loginBtn = document.getElementById("login-btn");
    const logoutBtn = document.getElementById("logout-btn");
    const feedbackEl = document.getElementById("auth-feedback");
    const backendStatusEl = document.getElementById("backend-auth-status");
    const authFormEl = document.getElementById("auth-form");
    const signedInPanelEl = document.getElementById("signed-in-panel");
    const userEmailEl = document.getElementById("user-email");

    if (isConfigPlaceholder()) {
        setFeedback(
            feedbackEl,
            "Firebase Web SDK is not configured yet. Update app/static/js/firebase-config.js.",
            "error"
        );
        if (registerBtn) registerBtn.disabled = true;
        if (loginBtn) loginBtn.disabled = true;
        return;
    }

    const app = initializeApp(firebaseConfig);
    auth = getAuth(app);

    onAuthStateChanged(auth, async (user) => {
        if (user) {
            if (authFormEl) authFormEl.hidden = true;
            if (signedInPanelEl) signedInPanelEl.hidden = false;
            if (userEmailEl) userEmailEl.textContent = user.email || user.uid;
            await verifyTokenWithBackend(user, backendStatusEl);
        } else {
            if (authFormEl) authFormEl.hidden = false;
            if (signedInPanelEl) signedInPanelEl.hidden = true;
            if (userEmailEl) userEmailEl.textContent = "";
            setFeedback(backendStatusEl, "");
        }
    });

    registerBtn?.addEventListener("click", async () => {
        const email = emailInput.value.trim();
        const password = passwordInput.value;
        if (!email || !password) {
            setFeedback(feedbackEl, "Please enter both email and password.", "error");
            return;
        }
        setFeedback(feedbackEl, "Creating account...");
        try {
            await createUserWithEmailAndPassword(auth, email, password);
            setFeedback(feedbackEl, "Registration successful.", "ok");
            passwordInput.value = "";
        } catch (err) {
            setFeedback(feedbackEl, formatAuthError(err), "error");
        }
    });

    loginBtn?.addEventListener("click", async () => {
        const email = emailInput.value.trim();
        const password = passwordInput.value;
        if (!email || !password) {
            setFeedback(feedbackEl, "Please enter both email and password.", "error");
            return;
        }
        setFeedback(feedbackEl, "Signing in...");
        try {
            await signInWithEmailAndPassword(auth, email, password);
            setFeedback(feedbackEl, "Signed in successfully.", "ok");
            passwordInput.value = "";
        } catch (err) {
            setFeedback(feedbackEl, formatAuthError(err), "error");
        }
    });

    logoutBtn?.addEventListener("click", async () => {
        try {
            await signOut(auth);
            setFeedback(feedbackEl, "Signed out.", "ok");
        } catch (err) {
            setFeedback(feedbackEl, formatAuthError(err), "error");
        }
    });
});
