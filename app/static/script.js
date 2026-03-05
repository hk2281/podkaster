// ── Вспомогательные функции ──

function showStatus(message, type) {
    const status = document.getElementById('status');
    status.textContent = message;
    status.className = `status ${type}`;
}

async function copyToClipboard(elementId) {
    const input = document.getElementById(elementId);
    try {
        await navigator.clipboard.writeText(input.value);
        const btn = input.nextElementSibling;
        const original = btn.textContent;
        btn.textContent = '✅';
        setTimeout(() => btn.textContent = original, 2000);
    } catch {
        // Если браузер запретил — просто выделяем текст
        input.select();
        input.setSelectionRange(0, 9999); // для мобильных
    }
}

// ── Главная функция ──

async function getStream() {
    const urlInput = document.getElementById('urlInput');
    const btn = document.getElementById('streamBtn');
    const result = document.getElementById('result');

    const url = urlInput.value.trim();

    if (!url) {
        showStatus('Вставь ссылку на YouTube видео', 'error');
        return;
    }

    btn.disabled = true;
    result.classList.add('hidden');
    showStatus('⏳ Получаю ссылку на аудио...', 'loading');

    try {
        const response = await fetch('/get-stream-url', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url }),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Что-то пошло не так');
        }

        const data = await response.json();

        document.getElementById('videoTitle').textContent = data.title;
        document.getElementById('streamUrl').value = data.stream_url;

        const proxyUrl = `${window.location.origin}/stream?url=${encodeURIComponent(url)}`;
        document.getElementById('proxyUrl').value = proxyUrl;

        result.classList.remove('hidden');

        // Пробуем автокопирование — если не разрешено просто пропускаем
        try {
            await navigator.clipboard.writeText(data.stream_url);
            showStatus('✅ Готово! Прямая ссылка скопирована в буфер', 'success');
            const copyBtn = document.querySelector('#streamUrl + button');
            copyBtn.textContent = '✅';
            setTimeout(() => copyBtn.textContent = '📋', 2000);
        } catch {
            // HTTP / ограничения браузера — просто показываем результат
            showStatus('✅ Готово! Нажми 📋 чтобы скопировать ссылку', 'success');
        }

    } catch (err) {
        showStatus(`❌ Ошибка: ${err.message}`, 'error');
    } finally {
        btn.disabled = false;
    }
}

// ── Enter для отправки ──
document.getElementById('urlInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') getStream();
});
