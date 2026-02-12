document.addEventListener('DOMContentLoaded', () => {
    // Check if we are on the homepage (featured-tournaments element exists)
    const tournamentContainer = document.querySelector('.featured-tournaments');
    
    if (tournamentContainer) {
        fetchTournaments();
    }
});

async function fetchTournaments() {
    try {
        const response = await fetch('/api/tournaments');
        const tournaments = await response.json();
        const container = document.querySelector('.featured-tournaments');

        if (tournaments.length === 0) {
            container.innerHTML += '<p>No tournaments scheduled yet.</p>';
            return;
        }

        // Create HTML for each tournament
        let html = '<div class="tournament-list">';
        tournaments.forEach(tour => {
            html += `
                <div class="tournament-card">
                    <h3>${tour.title}</h3>
                    <p><strong>Game:</strong> ${tour.game}</p>
                    <p><strong>Fee:</strong> $${tour.entry_fee}</p>
                    <p><strong>Status:</strong> ${tour.status}</p>
                    <a href="/tournament/${tour.id}" class="btn-small">View Details</a>
                </div>
            `;
        });
        html += '</div>';
        
        container.innerHTML += html;
    } catch (error) {
        console.error('Error fetching tournaments:', error);
    }
}