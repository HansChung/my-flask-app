let autoSaveTimer;

function autoSave() {
    const essay = document.getElementById('essay').value;
    if (essay.trim()) {
        localStorage.setItem('draft_essay', essay);
        showSaveNotification('草稿已自動儲存');
    }
}

document.getElementById('essay').addEventListener('input', () => {
    clearTimeout(autoSaveTimer);
    autoSaveTimer = setTimeout(autoSave, 3000);
});

function formatResult(result) {
    const resultDiv = document.getElementById('result');
    resultDiv.innerHTML = ''; // 清空現有內容

    // 將回應文字按段落分割
    const sections = result.split('\n\n');
    
    sections.forEach(section => {
        if (section.includes('分數')) {
            // 處理分數區塊
            const scoreDiv = document.createElement('div');
            scoreDiv.className = 'score';
            scoreDiv.textContent = section;
            resultDiv.appendChild(scoreDiv);
        }
        else if (section.includes('原文：')) {
            // 處理批改區塊
            const correctionBlock = document.createElement('div');
            correctionBlock.className = 'correction-block';
            
            // 分割原文和建議
            const parts = section.split('\n');
            parts.forEach(part => {
                const div = document.createElement('div');
                if (part.startsWith('原文：')) {
                    div.className = 'original-text';
                    div.textContent = part;
                } else if (part.startsWith('建議：')) {
                    div.className = 'suggested-text';
                    div.textContent = part;
                }
                correctionBlock.appendChild(div);
            });
            
            resultDiv.appendChild(correctionBlock);
        }
        else if (section.includes('整體評語')) {
            // 處理整體評語
            const commentsDiv = document.createElement('div');
            commentsDiv.className = 'overall-comments';
            
            const comments = section.split('\n');
            comments.forEach(comment => {
                if (comment.trim() && comment !== '整體評語：') {
                    const commentSection = document.createElement('div');
                    commentSection.className = 'comment-section';
                    
                    const titleDiv = document.createElement('div');
                    titleDiv.className = 'comment-title';
                    titleDiv.textContent = comment.split('：')[0];
                    
                    const contentDiv = document.createElement('div');
                    contentDiv.textContent = comment.split('：')[1];
                    
                    commentSection.appendChild(titleDiv);
                    commentSection.appendChild(contentDiv);
                    commentsDiv.appendChild(commentSection);
                }
            });
            
            resultDiv.appendChild(commentsDiv);
        }
    });
}

function submitEssay() {
    const title = document.getElementById('title')?.value || '';
    const essay = document.getElementById('essay').value;
    const level = document.getElementById('level').value;
    
    if (!essay.trim()) {
        alert('請輸入作文內容！');
        return;
    }

    // 如果有標題，在內容前加上標題標記
    const fullContent = title ? `# ${title}\n\n${essay}` : essay;

    const resultDiv = document.getElementById('result');
    resultDiv.innerHTML = '批改中，請稍候...';

    fetch('/evaluate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            text: fullContent,
            level: level
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            resultDiv.innerHTML = `錯誤：${data.error}`;
        } else {
            resultDiv.innerHTML = data.result;
            showNotification('批改完成並已儲存！');
        }
    })
    .catch(error => {
        resultDiv.innerHTML = `發生錯誤：${error}`;
    });
}

function filterTemplates() {
    const level = document.getElementById('levelFilter').value;
    const category = document.getElementById('categoryFilter').value;
    
    fetch(`/api/templates?level=${level}&category=${category}`)
        .then(response => response.json())
        .then(templates => {
            const container = document.getElementById('templatesContainer');
            container.innerHTML = templates.map(template => `
                <div class="template-card" onclick="viewTemplate(${template.id})">
                    <h3>${template.title}</h3>
                    <div class="template-info">
                        <span class="level-badge">${template.level}</span>
                        <span class="category-badge">${template.category}</span>
                    </div>
                    <div class="score">得分：${template.score}</div>
                </div>
            `).join('');
        });
}

// 添加通知功能
function showNotification(message) {
    const notification = document.createElement('div');
    notification.className = 'notification';
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
} 