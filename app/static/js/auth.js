import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.0/firebase-app.js";
import {
    getAuth,
    setPersistence,
    browserLocalPersistence,
    createUserWithEmailAndPassword,
    signInWithEmailAndPassword,
    sendEmailVerification,
    sendPasswordResetEmail,
    signOut,
    onAuthStateChanged
} from "https://www.gstatic.com/firebasejs/11.0.0/firebase-auth.js";
import { firebaseConfig } from "./firebase-config.js";

const AUTH_ERROR_MESSAGES = {
    "auth/email-already-in-use": "An account with this email already exists.",
    "auth/invalid-email": "Please enter a valid email address.",
    "auth/weak-password": "Password must be at least 6 characters long.",
    "auth/invalid-credential": "Invalid email or password.",
    "auth/user-not-found": "Invalid email or password.",
    "auth/wrong-password": "Invalid email or password.",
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

function setFeedback(el, message, type = "") {
    if (!el) return;
    el.textContent = message;
    el.className = "auth-feedback";
    if (type) el.classList.add(type);
}

function evaluatePasswordStrength(password) {
    if (!password) return { width: "0%", color: "transparent", label: "" };
    let score = 0;
    if (password.length >= 6) score += 1;
    if (password.length >= 10) score += 1;
    if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
    if (/\d/.test(password) || /[^A-Za-z0-9]/.test(password)) score += 1;

    if (score <= 1) return { width: "25%", color: "#dc2626", label: "Weak" };
    if (score === 2) return { width: "50%", color: "#d97706", label: "Fair" };
    if (score === 3) return { width: "75%", color: "#2563eb", label: "Good" };
    return { width: "100%", color: "#15803d", label: "Strong" };
}

document.addEventListener("DOMContentLoaded", async () => {
    const navbarEl = document.getElementById("app-navbar");
    const authViewEl = document.getElementById("auth-view");
    const dashboardViewEl = document.getElementById("dashboard-view");

    const loginPanel = document.getElementById("login-panel");
    const registerPanel = document.getElementById("register-panel");
    const forgotPanel = document.getElementById("forgot-panel");

    const loginForm = document.getElementById("login-form");
    const loginEmailInput = document.getElementById("login-email");
    const loginPasswordInput = document.getElementById("login-password");
    const loginBtn = document.getElementById("login-btn");
    const loginFeedback = document.getElementById("login-feedback");
    const resendBox = document.getElementById("resend-verification-box");
    const resendBtn = document.getElementById("resend-verification-btn");

    const registerForm = document.getElementById("register-form");
    const regFullName = document.getElementById("reg-full-name");
    const regUsn = document.getElementById("reg-usn");
    const regPhone = document.getElementById("reg-phone");
    const regDepartment = document.getElementById("reg-department");
    const regEmail = document.getElementById("reg-email");
    const regPassword = document.getElementById("reg-password");
    const regConfirmPassword = document.getElementById("reg-confirm-password");
    const registerBtn = document.getElementById("register-btn");
    const registerFeedback = document.getElementById("register-feedback");
    const strengthBar = document.getElementById("strength-bar");
    const strengthLabel = document.getElementById("strength-label");

    const forgotForm = document.getElementById("forgot-form");
    const forgotEmail = document.getElementById("forgot-email");
    const forgotBtn = document.getElementById("forgot-btn");
    const forgotFeedback = document.getElementById("forgot-feedback");

    const logoutBtn = document.getElementById("logout-btn");
    const navUserName = document.getElementById("nav-user-name");
    const navUserSub = document.getElementById("nav-user-sub");
    const dashboardSummary = document.getElementById("dashboard-profile-summary");

    let isRegistering = false;
    let pendingUnverifiedCreds = null;

    function showPanel(panelName) {
        if (loginPanel) loginPanel.hidden = panelName !== "login";
        if (registerPanel) registerPanel.hidden = panelName !== "register";
        if (forgotPanel) forgotPanel.hidden = panelName !== "forgot";
        if (resendBox) resendBox.hidden = true;
    }

    function showAuthView() {
        if (navbarEl) navbarEl.hidden = true;
        if (authViewEl) authViewEl.hidden = false;
        if (dashboardViewEl) dashboardViewEl.hidden = true;
    }

    function showDashboardView() {
        if (navbarEl) navbarEl.hidden = false;
        if (authViewEl) authViewEl.hidden = true;
        if (dashboardViewEl) dashboardViewEl.hidden = false;
    }

    // Show/hide password toggles
    document.querySelectorAll(".toggle-password").forEach((btn) => {
        btn.addEventListener("click", () => {
            const target = document.getElementById(btn.dataset.target);
            if (!target) return;
            const isHidden = target.type === "password";
            target.type = isHidden ? "text" : "password";
            btn.textContent = isHidden ? "Hide" : "Show";
            btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
        });
    });

    // Panel navigation
    document.getElementById("go-register-btn")?.addEventListener("click", () => {
        setFeedback(loginFeedback, "");
        showPanel("register");
    });
    document.getElementById("go-forgot-btn")?.addEventListener("click", () => {
        setFeedback(loginFeedback, "");
        setFeedback(forgotFeedback, "");
        showPanel("forgot");
    });
    document.getElementById("go-login-from-reg-btn")?.addEventListener("click", () => {
        setFeedback(registerFeedback, "");
        showPanel("login");
    });
    document.getElementById("go-login-from-forgot-btn")?.addEventListener("click", () => {
        setFeedback(forgotFeedback, "");
        showPanel("login");
    });

    // Password strength meter
    regPassword?.addEventListener("input", () => {
        const result = evaluatePasswordStrength(regPassword.value);
        if (strengthBar) {
            strengthBar.style.width = result.width;
            strengthBar.style.backgroundColor = result.color;
        }
        if (strengthLabel) {
            strengthLabel.textContent = result.label ? `Password strength: ${result.label}` : "";
        }
    });

    if (isConfigPlaceholder()) {
        setFeedback(
            loginFeedback,
            "Firebase Web SDK is not configured yet. Update app/static/js/firebase-config.js.",
            "error"
        );
        if (loginBtn) loginBtn.disabled = true;
        if (registerBtn) registerBtn.disabled = true;
        return;
    }

    const app = initializeApp(firebaseConfig);
    const auth = getAuth(app);
    await setPersistence(auth, browserLocalPersistence);

    async function verifyAndLoadProfile(user) {
        const idToken = await user.getIdToken();
        const meResp = await fetch("/api/auth/me", {
            headers: { Authorization: `Bearer ${idToken}` }
        });
        if (!meResp.ok) {
            throw new Error("Backend token verification failed.");
        }

        const profResp = await fetch("/api/auth/profile", {
            headers: { Authorization: `Bearer ${idToken}` }
        });
        const profData = await profResp.json();
        if (!profResp.ok || !profData.profile) {
            throw new Error(profData.message || profData.error || "Unable to load student profile.");
        }

        const p = profData.profile;
        if (navUserName) navUserName.textContent = p.full_name || p.email;
        if (navUserSub) navUserSub.textContent = `${p.usn} • ${p.department} • ${p.email}`;
        if (dashboardSummary) {
            dashboardSummary.textContent = `${p.full_name} (${p.usn}) — ${p.department_name || p.department}`;
        }
    }

    onAuthStateChanged(auth, async (user) => {
        if (isRegistering) return;

        if (!user) {
            showAuthView();
            window.dispatchEvent(new CustomEvent("campusvoice:auth-changed", { detail: { user: null } }));
            return;
        }

        if (!user.emailVerified) {
            await signOut(auth);
            showAuthView();
            showPanel("login");
            if (resendBox) resendBox.hidden = false;
            window.dispatchEvent(new CustomEvent("campusvoice:auth-changed", { detail: { user: null } }));
            return;
        }

        try {
            await verifyAndLoadProfile(user);
            showDashboardView();
            window.dispatchEvent(new CustomEvent("campusvoice:auth-changed", { detail: { user } }));
        } catch (err) {
            await signOut(auth);
            showAuthView();
            setFeedback(loginFeedback, err.message || "Session verification failed. Please sign in again.", "error");
            window.dispatchEvent(new CustomEvent("campusvoice:auth-changed", { detail: { user: null } }));
        }
    });

    // Registration
    function clearRegErrors() {
        ["err-full-name", "err-usn", "err-phone", "err-department", "err-email", "err-password", "err-confirm-password"].forEach((id) => {
            const el = document.getElementById(id);
            if (el) el.textContent = "";
        });
    }

    function validateRegistrationForm() {
        clearRegErrors();
        let valid = true;

        const fullName = regFullName.value.trim();
        const usn = regUsn.value.trim();
        const phoneDigits = regPhone.value.trim().replace(/[\s\-()+]/g, "");
        const department = regDepartment.value.trim();
        const email = regEmail.value.trim();
        const password = regPassword.value;
        const confirmPassword = regConfirmPassword.value;

        if (!fullName) {
            document.getElementById("err-full-name").textContent = "Full name is required.";
            valid = false;
        }
        if (!usn) {
            document.getElementById("err-usn").textContent = "USN is required.";
            valid = false;
        }
        if (!/^\d{10,15}$/.test(phoneDigits)) {
            document.getElementById("err-phone").textContent = "Enter a valid 10–15 digit phone number.";
            valid = false;
        }
        if (!department) {
            document.getElementById("err-department").textContent = "Please select your department.";
            valid = false;
        }
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            document.getElementById("err-email").textContent = "Enter a valid email address.";
            valid = false;
        }
        if (password.length < 6) {
            document.getElementById("err-password").textContent = "Password must be at least 6 characters.";
            valid = false;
        }
        if (password !== confirmPassword) {
            document.getElementById("err-confirm-password").textContent = "Passwords do not match.";
            valid = false;
        }
        return valid;
    }

    registerForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        setFeedback(registerFeedback, "");
        if (!validateRegistrationForm()) return;

        isRegistering = true;
        registerBtn.disabled = true;
        registerBtn.textContent = "Creating Account...";
        setFeedback(registerFeedback, "Creating your CampusVoice account...");

        let createdUser = null;
        try {
            const cred = await createUserWithEmailAndPassword(
                auth,
                regEmail.value.trim(),
                regPassword.value
            );
            createdUser = cred.user;

            const idToken = await createdUser.getIdToken();
            const profResp = await fetch("/api/auth/register-profile", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    Authorization: `Bearer ${idToken}`
                },
                body: JSON.stringify({
                    full_name: regFullName.value.trim(),
                    usn: regUsn.value.trim().toUpperCase(),
                    phone_number: regPhone.value.trim(),
                    department: regDepartment.value.trim()
                })
            });

            const profData = await profResp.json();
            if (!profResp.ok) {
                try {
                    await createdUser.delete();
                } catch (_) {
                    // Best-effort rollback if profile creation fails
                }
                throw new Error(profData.message || profData.error || "Profile creation failed.");
            }

            await sendEmailVerification(createdUser);
            await signOut(auth);

            registerForm.reset();
            if (strengthBar) strengthBar.style.width = "0%";
            if (strengthLabel) strengthLabel.textContent = "";

            showPanel("login");
            setFeedback(
                loginFeedback,
                "Your CampusVoice account has been created. Please verify your email address before logging in.",
                "ok"
            );
        } catch (err) {
            setFeedback(registerFeedback, formatAuthError(err), "error");
        } finally {
            isRegistering = false;
            registerBtn.disabled = false;
            registerBtn.textContent = "Create Account";
        }
    });

    // Login
    loginForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        setFeedback(loginFeedback, "");
        if (resendBox) resendBox.hidden = true;

        const email = loginEmailInput.value.trim();
        const password = loginPasswordInput.value;
        if (!email || !password) {
            setFeedback(loginFeedback, "Please enter both email and password.", "error");
            return;
        }

        loginBtn.disabled = true;
        loginBtn.textContent = "Signing In...";
        try {
            const cred = await signInWithEmailAndPassword(auth, email, password);
            if (!cred.user.emailVerified) {
                pendingUnverifiedCreds = { email, password };
                await signOut(auth);
                if (resendBox) resendBox.hidden = false;
                setFeedback(loginFeedback, "Please verify your email address before logging in.", "error");
                return;
            }
            loginPasswordInput.value = "";
        } catch (err) {
            setFeedback(loginFeedback, formatAuthError(err), "error");
        } finally {
            loginBtn.disabled = false;
            loginBtn.textContent = "Sign In";
        }
    });

    // Resend verification
    resendBtn?.addEventListener("click", async () => {
        if (!pendingUnverifiedCreds) {
            setFeedback(loginFeedback, "Please enter your email and password and click Sign In first.", "error");
            return;
        }
        resendBtn.disabled = true;
        try {
            const cred = await signInWithEmailAndPassword(
                auth,
                pendingUnverifiedCreds.email,
                pendingUnverifiedCreds.password
            );
            await sendEmailVerification(cred.user);
            await signOut(auth);
            setFeedback(loginFeedback, "Verification email resent. Please check your inbox.", "ok");
        } catch (err) {
            setFeedback(loginFeedback, formatAuthError(err), "error");
        } finally {
            resendBtn.disabled = false;
        }
    });

    // Forgot password
    forgotForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const email = forgotEmail.value.trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            setFeedback(forgotFeedback, "Please enter a valid email address.", "error");
            return;
        }
        forgotBtn.disabled = true;
        forgotBtn.textContent = "Sending...";
        try {
            await sendPasswordResetEmail(auth, email);
            setFeedback(
                forgotFeedback,
                "If an account exists for that email, a password reset link has been sent.",
                "ok"
            );
        } catch (err) {
            setFeedback(forgotFeedback, formatAuthError(err), "error");
        } finally {
            forgotBtn.disabled = false;
            forgotBtn.textContent = "Send Reset Link";
        }
    });

    // Logout
    logoutBtn?.addEventListener("click", async () => {
        try {
            await signOut(auth);
            showPanel("login");
            setFeedback(loginFeedback, "You have been signed out.", "ok");
        } catch (err) {
            setFeedback(loginFeedback, formatAuthError(err), "error");
        }
    });
});
