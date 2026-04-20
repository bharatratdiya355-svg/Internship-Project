/**
 * Money Trails — Client-side JavaScript
 * Mobile menu, flash auto-dismiss, and animations
 */

document.addEventListener('DOMContentLoaded', function () {

    // --- Mobile Sidebar Toggle ---
    const sidebar = document.getElementById('sidebar');
    const toggle = document.getElementById('mobile-toggle');

    if (toggle && sidebar) {
        toggle.addEventListener('click', function () {
            sidebar.classList.toggle('open');
            toggle.classList.toggle('active');
        });

        // Close sidebar on outside click (mobile)
        document.addEventListener('click', function (e) {
            if (window.innerWidth <= 768 &&
                sidebar.classList.contains('open') &&
                !sidebar.contains(e.target) &&
                !toggle.contains(e.target)) {
                sidebar.classList.remove('open');
                toggle.classList.remove('active');
            }
        });
    }

    // --- Auto-dismiss flash messages ---
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(function (flash) {
        setTimeout(function () {
            flash.style.opacity = '0';
            flash.style.transform = 'translateY(-10px)';
            setTimeout(function () { flash.remove(); }, 300);
        }, 4000);
    });

    // --- Animate stat values (count-up effect) ---
    const statValues = document.querySelectorAll('.stat-value[data-value]');
    statValues.forEach(function (el) {
        const finalValue = parseFloat(el.dataset.value);
        if (isNaN(finalValue) || finalValue === 0) return;

        const duration = 1200;
        const startTime = performance.now();
        const isNegative = finalValue < 0;
        const absValue = Math.abs(finalValue);

        function animate(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
            const currentValue = absValue * eased;

            const prefix = isNegative ? '-₹' : '₹';
            el.textContent = prefix + currentValue.toFixed(2);

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        }

        requestAnimationFrame(animate);
    });

    // --- Stagger transaction item animations ---
    const txnItems = document.querySelectorAll('.transaction-item');
    txnItems.forEach(function (item, index) {
        item.style.animationDelay = (0.05 * index) + 's';
    });

});
