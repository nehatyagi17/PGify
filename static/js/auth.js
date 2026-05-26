document.addEventListener('DOMContentLoaded', () => {
    
    // Login Form Handler
    const loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const btn = loginForm.querySelector('button[type="submit"]');
            const originalText = btn.innerHTML;
            
            // Client-side validation
            const email = document.getElementById('email').value.trim();
            const password = document.getElementById('password').value.trim();
            
            if (!email || !password) {
                showToast('Email and Password are required', 'error');
                return;
            }
            
            btn.innerHTML = '<span class="spinner"></span> Logging in...';
            btn.disabled = true;
            
            const reqData = { email, password };
            
            const response = await apiCall('/api/auth/login', 'POST', reqData);
            
            if (response.success) {
                showToast(response.message, 'success');
                // Redirect based on role
                const role = response.data.role;
                setTimeout(() => {
                    if (role === 'student') window.location.href = '/student/dashboard';
                    else if (role === 'owner') window.location.href = '/owner/dashboard';
                    else if (role === 'admin') window.location.href = '/admin/dashboard';
                }, 1000);
            } else {
                showToast(response.message || 'Login failed', 'error');
                btn.innerHTML = originalText;
                btn.disabled = false;
            }
        });
    }

    // Register Form Handler
    const registerForm = document.getElementById('register-form');
    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const btn = registerForm.querySelector('button[type="submit"]');
            const originalText = btn.innerHTML;
            
            // Validation
            const name = document.getElementById('name').value.trim();
            const email = document.getElementById('email').value.trim();
            const password = document.getElementById('password').value;
            const confirm = document.getElementById('confirm_password').value;
            const phone = document.getElementById('phone').value.trim();
            const gender = document.querySelector('input[name="gender"]:checked')?.value;
            const role = document.getElementById('role').value;
            
            if (!name || !email || !password || !confirm || !role || !gender) {
                showToast('Please fill all required fields', 'error');
                return;
            }
            
            if (password !== confirm) {
                showToast('Passwords do not match', 'error');
                return;
            }
            
            if (password.length < 8) {
                showToast('Password must be at least 8 characters long', 'error');
                return;
            }
            
            btn.innerHTML = '<span class="spinner"></span> Registering...';
            btn.disabled = true;
            
            const reqData = { name, email, password, phone, gender, role };
            
            const response = await apiCall('/api/auth/register', 'POST', reqData);
            
            if (response.success) {
                showToast('Registration successful! Redirecting to login...', 'success');
                setTimeout(() => {
                    window.location.href = '/login';
                }, 2000);
            } else {
                showToast(response.message || 'Registration failed', 'error');
                btn.innerHTML = originalText;
                btn.disabled = false;
            }
        });
        
        // Password strength indicator
        const pwdInput = document.getElementById('password');
        if (pwdInput) {
            pwdInput.addEventListener('input', (e) => {
                const val = e.target.value;
                const strengthBar = document.getElementById('pwd-strength');
                if (strengthBar) {
                    if (val.length === 0) {
                        strengthBar.style.width = '0%';
                        strengthBar.style.backgroundColor = 'transparent';
                    } else if (val.length < 5) {
                        strengthBar.style.width = '33%';
                        strengthBar.style.backgroundColor = 'var(--danger)';
                    } else if (val.length < 8) {
                        strengthBar.style.width = '66%';
                        strengthBar.style.backgroundColor = 'var(--warning)';
                    } else {
                        strengthBar.style.width = '100%';
                        strengthBar.style.backgroundColor = 'var(--success)';
                    }
                }
            });
        }
    }
});
