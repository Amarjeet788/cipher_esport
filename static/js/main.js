(function () {
    function formatRemaining(milliseconds) {
        const totalSeconds = Math.max(0, Math.floor(milliseconds / 1000));
        const days = Math.floor(totalSeconds / 86400);
        const hours = Math.floor((totalSeconds % 86400) / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        const seconds = totalSeconds % 60;
        return `${days}d ${String(hours).padStart(2, '0')}h ${String(minutes).padStart(2, '0')}m ${String(seconds).padStart(2, '0')}s`;
    }

    function initRoomTimer() {
        const box = document.getElementById('room-status-box');
        if (!box) return;
        const message = document.getElementById('room-timer-message');
        const countdown = document.getElementById('room-countdown');
        const start = new Date(box.dataset.startDate.replace(' ', 'T')).getTime();
        const hasRoom = box.dataset.hasRoom === 'true';

        function update() {
            const remaining = start - Date.now();
            if (remaining > 0) {
                message.textContent = hasRoom ? 'Room credentials are ready. The event starts in:' : 'Room credentials will be published before the event:';
                countdown.textContent = formatRemaining(remaining);
            } else {
                message.textContent = hasRoom ? 'Room is live. Join with the credentials below.' : 'Room credentials are not available yet.';
                countdown.textContent = hasRoom ? 'Event in progress' : 'Please check back shortly.';
            }
        }

        update();
        window.setInterval(update, 1000);
    }

    function initNavigation() {
        const toggle = document.getElementById('navToggle');
        const menu = document.getElementById('navMenu');
        if (!toggle || !menu) return;

        function closeMenu() {
            menu.classList.remove('open');
            toggle.setAttribute('aria-expanded', 'false');
        }

        toggle.addEventListener('click', function () {
            const isOpen = menu.classList.toggle('open');
            toggle.setAttribute('aria-expanded', String(isOpen));
        });

        menu.addEventListener('click', function (event) {
            if (event.target.closest('a')) closeMenu();
        });

        document.addEventListener('click', function (event) {
            if (!menu.contains(event.target) && !toggle.contains(event.target)) closeMenu();
        });

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') closeMenu();
        });
    }

    function initTabs() {
        document.querySelectorAll('.tab-button').forEach(function (button) {
            function activateTab() {
                const shell = button.closest('[data-tab-scope]') || button.closest('.results-shell') || button.closest('.page-container');
                if (!shell) return;
                shell.querySelectorAll('.tab-button').forEach((tab) => {
                    tab.classList.remove('is-active');
                    tab.setAttribute('aria-selected', 'false');
                });
                shell.querySelectorAll('.tab-panel').forEach((panel) => {
                    panel.classList.remove('is-active');
                    panel.hidden = true;
                });
                button.classList.add('is-active');
                button.setAttribute('aria-selected', 'true');
                const panel = shell.querySelector(`#${button.dataset.tabTarget}`);
                if (!panel) return;
                panel.setAttribute('aria-labelledby', button.id);
                panel.hidden = false;
                panel.classList.add('is-active');
                if (shell.closest('.page-container')) {
                    const url = new URL(window.location.href);
                    url.searchParams.set(button.dataset.queryKey || 'tab', button.dataset.queryValue || button.dataset.tabTarget);
                    url.searchParams.delete('page');
                    if ((button.dataset.queryKey || 'tab') === 'tab') {
                        url.searchParams.set('phase', 'upcoming');
                    }
                    window.history.replaceState({}, '', url);
                }
            }

            button.addEventListener('click', activateTab);
            button.addEventListener('keydown', function (event) {
                if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
                    const tabs = Array.from(button.parentElement.querySelectorAll('[role="tab"]'));
                    const offset = event.key === 'ArrowRight' ? 1 : -1;
                    const nextTab = tabs[(tabs.indexOf(button) + offset + tabs.length) % tabs.length];
                    nextTab.focus();
                    nextTab.click();
                }
            });
        });
    }

    function initTeamPlayers() {
        const teamSelector = document.querySelector('[data-team-selector]');
        const playerSelect = document.querySelector('[data-team-players]');
        if (!teamSelector || !playerSelect) return;

        function filterPlayers() {
            const teamId = teamSelector.value;
            Array.from(playerSelect.options).forEach((option) => {
                const isVisible = teamId !== '' && option.dataset.teamId === teamId;
                option.hidden = !isVisible;
                option.selected = false;
            });
            playerSelect.disabled = teamId === '';
        }

        teamSelector.addEventListener('change', filterPlayers);
        filterPlayers();
    }

    function initAdminResultRefresh() {
        const refreshButton = document.getElementById('refresh-participants');
        if (!refreshButton) return;

        const eventTypeSelect = document.querySelector('select[name="event_type"]');
        const eventIdSelect = document.querySelector('select[name="event_id"]');
        const participantSelect = document.getElementById('result-participants');
        const refreshNote = document.querySelector('.refresh-note');

        if (!eventTypeSelect || !eventIdSelect || !participantSelect) return;

        refreshButton.addEventListener('click', async function () {
            const eventType = eventTypeSelect.value;
            const eventId = eventIdSelect.value;
            if (!eventType || !eventId) return;

            refreshButton.disabled = true;
            refreshButton.textContent = 'Refreshing...';
            if (refreshNote) {
                refreshNote.textContent = 'Refreshing participants…';
            }

            try {
                const response = await fetch(`/admin/results/participants?event_type=${encodeURIComponent(eventType)}&event_id=${encodeURIComponent(eventId)}`);
                if (!response.ok) {
                    throw new Error('Unable to refresh participants.');
                }
                const data = await response.json();
                if (!data.participants) {
                    throw new Error('No participants returned.');
                }

                participantSelect.innerHTML = '<option value="" disabled selected>Select participant</option>';
                data.participants.forEach((participant) => {
                    const option = document.createElement('option');
                    option.value = participant;
                    option.textContent = participant;
                    participantSelect.appendChild(option);
                });

                if (refreshNote) {
                    refreshNote.textContent = `Loaded ${data.participants.length} participant(s).`;
                }
            } catch (error) {
                if (refreshNote) {
                    refreshNote.textContent = 'Failed to refresh participants. Please try again.';
                }
                console.error(error);
            } finally {
                refreshButton.disabled = false;
                refreshButton.textContent = 'Refresh participants';
            }
        });
    }

    function initEventSearch() {
        const input = document.querySelector('[data-event-search]');
        if (!input) return;
        const cards = document.querySelectorAll('.event-card');
        input.addEventListener('input', function () {
            const query = input.value.trim().toLowerCase();
            cards.forEach((card) => {
                card.hidden = query !== '' && !card.dataset.search.toLowerCase().includes(query);
            });
            document.querySelectorAll('[data-search-empty]').forEach((emptyMessage) => {
                const panel = emptyMessage.previousElementSibling;
                const visibleCards = panel ? panel.querySelectorAll('.event-card:not([hidden])').length : 0;
                emptyMessage.hidden = query === '' || visibleCards > 0;
            });
        });
    }

    function initNavIcons() {
        const profileIcon = document.querySelector('.profile-icon');
        const notificationsIcon = document.querySelector('.notifications-icon');
        
        if (profileIcon && window.location.pathname.startsWith('/profile')) {
            profileIcon.classList.add('active');
        }
        
        if (notificationsIcon && window.location.pathname.startsWith('/notifications')) {
            notificationsIcon.classList.add('active');
        }

        // Check for unread notifications (you can update this based on your backend logic)
        // For now, this shows how to add the notification badge
        if (notificationsIcon && document.body.dataset.hasNotifications === 'true') {
            notificationsIcon.classList.add('has-notifications');
        }
    }

    initRoomTimer();
    initNavigation();
    initNavIcons();
    initTabs();
    initTeamPlayers();
    initAdminResultRefresh();
    initEventSearch();
})();
