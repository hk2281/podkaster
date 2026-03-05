async function downloadMp3() {
    const urlInput = document.getElementById('urlInput');
    const btn = document.getElementById('downloadBtn');
    const status = document.getElementById('status');

    const url = urlInput.value.trim();

    if (!url) {
        showStatus('Вставь ссылку на YouTube видео', 'error');
        return;
    }

    btn.disabled = true;
    showStatus('⏳ Скачиваю и конвертирую... Подожди немного', 'loading');

    try {
        const response = await fetch('/download', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url }),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Что-то пошло не так');
        }

        // Получаем файл и сразу скачиваем
        const blob = await response.blob();
        const downloadUrl = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = 'audio.mp3';
        a.click();
        URL.revokeObjectURL(downloadUrl);

        showStatus('✅ Готово! Файл скачан', 'success');
        urlInput.value = '';

    } catch (err) {
        showStatus(`❌ Ошибка: ${err.message}`, 'error');
    } finally {
        btn.disabled = false;
    }
}

function showStatus(message, type) {
    const status = document.getElementById('status');
    status.textContent = message;
    status.className = `status ${type}`;
}

// Скачать по Enter
document.getElementById('urlInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') downloadMp3();
});
