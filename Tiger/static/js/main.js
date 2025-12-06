document.addEventListener('DOMContentLoaded', function() {
    // 初始化 Mermaid
    mermaid.initialize({ 
        startOnLoad: true,
        theme: 'default',
        securityLevel: 'loose'
    });

    // 獲取 DOM 元素
    const showGenerateQuestionsBtn = document.getElementById('showGenerateQuestionsBtn');
    const showFreeChatBtn = document.getElementById('showFreeChatBtn');
    const showLessonPlanBtn = document.getElementById('showLessonPlanBtn');
    const showMindMapBtn = document.getElementById('showMindMapBtn');

    const generateQuestionsSection = document.getElementById('generateQuestionsSection');
    const freeChatSection = document.getElementById('freeChatSection');
    const lessonPlanSection = document.getElementById('lessonPlanSection');
    const mindMapSection = document.getElementById('mindMapSection');

    const generateBtn = document.getElementById('generateBtn');
    const pdfInput = document.getElementById('pdfInput');
    const keywordInput = document.getElementById('keywordInput');
    const singleChoiceCountInput = document.getElementById('singleChoiceCount');
    const multipleChoiceCountInput = document.getElementById('multipleChoiceCount');
    const trueFalseCountInput = document.getElementById('trueFalseCount');
    const shortAnswerCountInput = document.getElementById('shortAnswerCount');  // 新增簡答題數量輸入
    const useKeywordCheckbox = document.getElementById('useKeywordCheckbox');
    const languageSelect = document.getElementById('languageSelect');
    const resultDiv = document.getElementById('result');
    const copyBtn = document.getElementById('copyBtn');

    const chatInput = document.getElementById('chatInput');
    const sendChatBtn = document.getElementById('sendChatBtn');
    const chatResult = document.getElementById('chatResult');
    const copyChatBtn = document.getElementById('copyChatBtn');

    const lessonTopicInput = document.getElementById('lessonTopic');
    const gradeInput = document.getElementById('grade');
    const durationInput = document.getElementById('duration');
    const teachingModeSelect = document.getElementById('teachingMode');
    const generateLessonPlanBtn = document.getElementById('generateLessonPlanBtn');
    const lessonPlanResult = document.getElementById('lessonPlanResult');
    const copyLessonPlanBtn = document.getElementById('copyLessonPlanBtn');

    const mindMapTopicInput = document.getElementById('mindMapTopic');
    const mindMapDepthInput = document.getElementById('mindMapDepth');
    const generateMindMapBtn = document.getElementById('generateMindMapBtn');
    const mindMapResult = document.getElementById('mindMapResult');
    const copyMindMapBtn = document.getElementById('copyMindMapBtn');
    const downloadMindMapBtn = document.getElementById('downloadMindMapBtn');
    const pdfFileInput = document.getElementById('pdfFile');

    const showTTestBtn = document.getElementById('showTTestBtn');
    const tTestSection = document.getElementById('tTestSection');
    const tTestForm = document.getElementById('tTestForm');
    const tTestResults = document.getElementById('tTestResults');
    const tTestFile = document.getElementById('tTestFile');
    const testType = document.getElementById('testType');

    // 獲取新的 DOM 元素
    const showDiscussionFeedbackBtn = document.getElementById('showDiscussionFeedbackBtn');
    const discussionFeedbackSection = document.getElementById('discussionFeedbackSection');
    const generateFeedbackBtn = document.getElementById('generateFeedbackBtn');
    const studentCommentInput = document.getElementById('studentComment');
    const courseContextInput = document.getElementById('courseContext');
    const feedbackResult = document.getElementById('feedbackResult');
    const copyFeedbackBtn = document.getElementById('copyFeedbackBtn');

    // 獲取新的 DOM 元素
    const showCodeEvaluationBtn = document.getElementById('showCodeEvaluationBtn');
    const codeEvaluationSection = document.getElementById('codeEvaluationSection');
    const evaluateCodeBtn = document.getElementById('evaluateCodeBtn');
    const studentCode = document.getElementById('studentCode');
    const programmingLanguage = document.getElementById('programmingLanguage');
    const codeEvaluationResult = document.getElementById('codeEvaluationResult');
    const copyCodeEvaluationBtn = document.getElementById('copyCodeEvaluationBtn');

    // 獲取新的 DOM 元素
    const showAssignmentBtn = document.getElementById('showAssignmentBtn');
    const assignmentSection = document.getElementById('assignmentSection');
    const generateAssignmentBtn = document.getElementById('generateAssignmentBtn');
    const courseSubjectInput = document.getElementById('courseSubject');
    const gradeLevelInput = document.getElementById('gradeLevel');
    const difficultyLevelSelect = document.getElementById('difficultyLevel');
    const assignmentTypeInput = document.getElementById('assignmentType');
    const assignmentResult = document.getElementById('assignmentResult');
    const copyAssignmentBtn = document.getElementById('copyAssignmentBtn');

    // 獲取新的 DOM 元素
    const showRecommendationLetterBtn = document.getElementById('showRecommendationLetterBtn');
    const recommendationLetterSection = document.getElementById('recommendationLetterSection');
    const generateRecommendationLetterBtn = document.getElementById('generateRecommendationLetterBtn');
    const studentNameInput = document.getElementById('studentName');
    const studentAchievementsInput = document.getElementById('studentAchievements');
    const recommendationPurposeInput = document.getElementById('recommendationPurpose');
    const relationshipWithStudentInput = document.getElementById('relationshipWithStudent');
    const recommendationLetterResult = document.getElementById('recommendationLetterResult');
    const copyRecommendationLetterBtn = document.getElementById('copyRecommendationLetterBtn');

    const recommendationLanguageSelect = document.getElementById('recommendationLanguage');
    const otherLanguageInput = document.getElementById('otherLanguageInput');
    const otherLanguageSpecify = document.getElementById('otherLanguageSpecify');

    recommendationLanguageSelect.addEventListener('change', function() {
        if (this.value === 'other') {
            otherLanguageInput.style.display = 'block';
        } else {
            otherLanguageInput.style.display = 'none';
        }
    });

    // 獲取新的 DOM 素
    const showReadingComprehensionBtn = document.getElementById('showReadingComprehensionBtn');
    const readingComprehensionSection = document.getElementById('readingComprehensionSection');
    const generateReadingComprehensionBtn = document.getElementById('generateReadingComprehensionBtn');
    const readingTopicInput = document.getElementById('readingTopic');
    const readingLevelInput = document.getElementById('readingLevel');
    const readingLanguageSelect = document.getElementById('readingLanguage');
    const readingComprehensionResult = document.getElementById('readingComprehensionResult');
    const copyReadingComprehensionBtn = document.getElementById('copyReadingComprehensionBtn');

    // UI 切換邏輯
    function showSection(sectionName) {
        const sections = [generateQuestionsSection, freeChatSection, lessonPlanSection, mindMapSection, tTestSection, discussionFeedbackSection, codeEvaluationSection, assignmentSection, recommendationLetterSection, readingComprehensionSection];
        const buttons = [showGenerateQuestionsBtn, showFreeChatBtn, showLessonPlanBtn, showMindMapBtn, showTTestBtn, showDiscussionFeedbackBtn, showCodeEvaluationBtn, showAssignmentBtn, showRecommendationLetterBtn, showReadingComprehensionBtn];

        sections.forEach(section => section.classList.add('hidden'));
        buttons.forEach(button => button.classList.remove('active'));

        const targetSection = document.getElementById(`${sectionName}Section`);
        const targetButton = document.getElementById(`show${sectionName.charAt(0).toUpperCase() + sectionName.slice(1)}Btn`);

        if (targetSection) {
            targetSection.classList.remove('hidden');
        }
        if (targetButton) {
            targetButton.classList.add('active');
        }
    }

    // 綁定導航按鈕事件
    showGenerateQuestionsBtn.addEventListener('click', () => showSection('generateQuestions'));
    showFreeChatBtn.addEventListener('click', () => showSection('freeChat'));
    showLessonPlanBtn.addEventListener('click', () => showSection('lessonPlan'));
    showMindMapBtn.addEventListener('click', () => showSection('mindMap'));
    showTTestBtn.addEventListener('click', () => showSection('tTest'));
    showDiscussionFeedbackBtn.addEventListener('click', () => showSection('discussionFeedback'));
    showCodeEvaluationBtn.addEventListener('click', () => showSection('codeEvaluation'));
    showAssignmentBtn.addEventListener('click', () => showSection('assignment'));
    showRecommendationLetterBtn.addEventListener('click', () => showSection('recommendationLetter'));
    showReadingComprehensionBtn.addEventListener('click', () => showSection('readingComprehension'));
    
    // 落點預測按鈕 - 導向到新頁面
    const showPredictionBtn = document.getElementById('showPredictionBtn');
    if (showPredictionBtn) {
        showPredictionBtn.addEventListener('click', () => {
            window.location.href = '/prediction/';
        });
    }

    // 初始顯示生成題目部分
    showSection('generateQuestions');

    // 生成題目功能
    generateBtn.addEventListener('click', async function() {
        try {
            const keyword = keywordInput.value.trim();
            const singleChoice = parseInt(singleChoiceCountInput.value);
            const multipleChoice = parseInt(multipleChoiceCountInput.value);
            const trueFalse = parseInt(trueFalseCountInput.value);
            const shortAnswer = parseInt(shortAnswerCountInput.value);
            const useKeyword = useKeywordCheckbox.checked;
            const language = languageSelect.value;
            const pdfFile = pdfInput.files[0];

            if (isNaN(singleChoice) || isNaN(multipleChoice) || isNaN(trueFalse) || isNaN(shortAnswer)) {
                throw new Error('請輸入有效的題目數量');
            }

            resultDiv.innerText = '正在生成題目...';
            copyBtn.style.display = 'none';

            const formData = new FormData();
            formData.append('keyword', keyword);
            formData.append('singleChoiceCount', singleChoice);
            formData.append('multipleChoiceCount', multipleChoice);
            formData.append('trueFalseCount', trueFalse);
            formData.append('shortAnswerCount', shortAnswer);
            formData.append('useKeyword', useKeyword);
            formData.append('language', language);
            if (pdfFile) {
                formData.append('pdfFile', pdfFile);
            }

            const response = await fetch('/generate_questions', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            resultDiv.innerHTML = data.result.replace(/\n/g, '<br>');
            copyBtn.style.display = 'block';
        } catch (error) {
            console.error('Error:', error);
            resultDiv.innerHTML = `<span class="error">生成題目時發生錯誤：${error.message}</span>`;
            copyBtn.style.display = 'none';
        }
    });

    // 自由交談功能
    sendChatBtn.addEventListener('click', async function() {
        try {
            const message = chatInput.value.trim();
            if (!message) {
                throw new Error('請輸入問題');
            }

            chatResult.innerText = '正在處理您的問題...';
            copyChatBtn.style.display = 'none';

            const response = await fetch('/free_chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message: message }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            chatResult.innerHTML = data.result.replace(/\n/g, '<br>');
            copyChatBtn.style.display = 'block';
            chatInput.value = ''; // 清空輸入框
        } catch (error) {
            console.error('Error:', error);
            chatResult.innerHTML = `<span class="error">處理問題時發生錯誤：${error.message}</span>`;
            copyChatBtn.style.display = 'none';
        }
    });

    // 生成教案功能
    generateLessonPlanBtn.addEventListener('click', async function() {
        try {
            console.log('開始生成課程計畫');
            
            // 檢查每個元素是否存在
            const subjectElement = document.getElementById('lessonSubject');
            const gradeElement = document.getElementById('lessonGrade');
            const topicElement = document.getElementById('lessonTopic');
            const durationElement = document.getElementById('lessonDuration');
            const teachingMethodElement = document.getElementById('teachingMethod');
            const customTeachingMethodElement = document.getElementById('customTeachingMethod');

            if (!subjectElement || !gradeElement || !topicElement || !durationElement || !teachingMethodElement) {
                throw new Error('無法找到所有必要的表單元素');
            }

            const subject = subjectElement.value.trim();
            const grade = gradeElement.value.trim();
            const topic = topicElement.value.trim();
            const duration = durationElement.value.trim();
            const teachingMethod = teachingMethodElement.value;
            const customTeachingMethod = customTeachingMethodElement ? customTeachingMethodElement.value.trim() : '';

            if (!subject || !grade || !topic || !duration) {
                throw new Error('請填寫所有必要的課程計畫資訊');
            }

            const finalTeachingMethod = teachingMethod === 'other' ? customTeachingMethod : teachingMethod;

            if (teachingMethod === 'other' && !customTeachingMethod) {
                throw new Error('請填寫自定義教學方式');
            }

            lessonPlanResult.innerText = '正在生成課程計畫...';
            copyLessonPlanBtn.style.display = 'none';

            console.log('發送請求到後端');
            const response = await fetch('/generate_lesson_plan', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    subject: subject,
                    grade: grade,
                    topic: topic,
                    duration: duration,
                    teachingMethod: finalTeachingMethod,
                }),
            });

            console.log('收到後端響應');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            console.log('解析響應數據');
            const data = await response.json();
            console.log('課程計畫生成完成', data);

            if (data && data.result) {
                lessonPlanResult.innerHTML = data.result.replace(/\n/g, '<br>');
                copyLessonPlanBtn.style.display = 'block';
            } else if (data && data.message) {
                lessonPlanResult.innerHTML = `<p>${data.message}</p>`;
            } else if (data && data.error) {
                throw new Error(data.error);
            } else {
                throw new Error('未收到預期的課程計畫數據');
            }
        } catch (error) {
            console.error('Error:', error);
            lessonPlanResult.innerHTML = `<span class="error">生成課程計畫時發生錯誤：${error.message}</span>`;
            copyLessonPlanBtn.style.display = 'none';
        }
    });

    // 生成心智圖功能
    generateMindMapBtn.addEventListener('click', async function() {
        try {
            const topic = mindMapTopicInput.value.trim();
            const depth = mindMapDepthInput.value.trim();
            const pdfFile = pdfFileInput.files[0];

            if (!topic || !depth) {
                throw new Error('請填寫心智圖主題和深度');
            }

            mindMapResult.innerText = '正在生成心智圖...';
            copyMindMapBtn.style.display = 'none';
            downloadMindMapBtn.style.display = 'none';

            const formData = new FormData();
            formData.append('topic', topic);
            formData.append('depth', depth);
            if (pdfFile) {
                formData.append('pdfFile', pdfFile);
            }

            const response = await fetch('/generate_mind_map', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            console.log('Received data:', data);

            if (data.result && data.result.type === 'mermaid') {
                const mermaidCode = data.result.content.trim();
                console.log('Mermaid code:', mermaidCode);

                mindMapResult.innerHTML = `<div class="mermaid">${mermaidCode}</div>`;
                
                try {
                    await mermaid.parse(mermaidCode);
                    console.log('Mermaid parse successful');
                    
                    mermaid.init(undefined, document.querySelectorAll('.mermaid'));
                    console.log('Mermaid init successful');
                    
                    copyMindMapBtn.style.display = 'block';
                    downloadMindMapBtn.style.display = 'block';
                } catch (mermaidError) {
                    console.error('Mermaid error:', mermaidError);
                    mindMapResult.innerHTML = `<pre>${mermaidCode}</pre><p>無法渲染心智圖，但這是生成的代碼。</p>`;
                }
            } else {
                mindMapResult.innerText = data.result ? data.result.content : '無法生成心智圖';
                copyMindMapBtn.style.display = 'block';
                downloadMindMapBtn.style.display = 'none';
            }
        } catch (error) {
            console.error('Error:', error);
            mindMapResult.innerHTML = `<span class="error">生成心智圖時發生錯誤：${error.message}</span>`;
            copyMindMapBtn.style.display = 'none';
            downloadMindMapBtn.style.display = 'none';
        }
    });

    // 複製功能
    function handleCopy(element, contentType) {
        const text = element.innerText;
        navigator.clipboard.writeText(text).then(() => {
            alert(`${contentType}已複製到剪貼板`);
        }).catch(err => {
            console.error(`Failed to copy ${contentType}: `, err);
        });
    }

    copyBtn.addEventListener('click', () => handleCopy(resultDiv, '題目'));
    copyChatBtn.addEventListener('click', () => handleCopy(chatResult, '回答'));
    copyLessonPlanBtn.addEventListener('click', () => handleCopy(lessonPlanResult, '教案'));

    copyMindMapBtn.addEventListener('click', function() {
        const mermaidDiv = mindMapResult.querySelector('.mermaid');
        if (mermaidDiv) {
            handleCopy(mermaidDiv, '心智圖代碼');
        } else {
            handleCopy(mindMapResult, '心智圖內容');
        }
    });

    // 下載心智圖
    downloadMindMapBtn.addEventListener('click', function() {
        const svg = mindMapResult.querySelector('svg');
        if (!svg) {
            alert('無法找到心智圖 SVG 元素');
            return;
        }
        
        const svgData = new XMLSerializer().serializeToString(svg);
        const svgBlob = new Blob([svgData], {type: "image/svg+xml;charset=utf-8"});
        const svgUrl = URL.createObjectURL(svgBlob);
        
        const downloadLink = document.createElement("a");
        downloadLink.href = svgUrl;
        downloadLink.download = "mindmap.svg";
        document.body.appendChild(downloadLink);
        downloadLink.click();
        document.body.removeChild(downloadLink);
        URL.revokeObjectURL(svgUrl);
    });

    // t 檢定功能
    tTestForm.addEventListener('submit', function(e) {
        e.preventDefault();
        console.log('T檢定表單已提交');

        const formData = new FormData(this);

        tTestResults.innerHTML = '<p>正在進行 t 檢定分析...</p>';

        fetch('/perform_t_test', {
            method: 'POST',
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('T檢定結果:', data);
            if (data.error) {
                throw new Error(data.error);
            }
            tTestResults.innerHTML = `
                <h3>T檢定結果</h3>
                <table>
                    <tr><td>t值:</td><td>${data.t_statistic.toFixed(4)}</td></tr>
                    <tr><td>p值:</td><td>${data.p_value.toFixed(4)}</td></tr>
                    <tr><td>結論:</td><td>${data.conclusion}</td></tr>
                </table>
                <h4>分析報告</h4>
                <pre>${data.analysis_report}</pre>
            `;
        })
        .catch(error => {
            console.error('執行T檢定時發生錯誤:', error);
            tTestResults.innerHTML = `<p class="error">執行T檢定時發生錯誤：${error.message}</p>`;
        });
    });

    // 生成討論區回饋功能
    generateFeedbackBtn.addEventListener('click', async function() {
        try {
            const studentComment = studentCommentInput.value.trim();
            const courseContext = courseContextInput.value.trim();

            if (!studentComment) {
                throw new Error('請輸入學生評論');
            }

            feedbackResult.innerText = '正在生成回饋...';
            copyFeedbackBtn.style.display = 'none';

            const response = await fetch('/generate_discussion_feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    studentComment: studentComment,
                    courseContext: courseContext
                }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            feedbackResult.innerHTML = data.result.replace(/\n/g, '<br>');
            copyFeedbackBtn.style.display = 'block';
        } catch (error) {
            console.error('Error:', error);
            feedbackResult.innerHTML = `<span class="error">生成回饋時發生錯誤：${error.message}</span>`;
            copyFeedbackBtn.style.display = 'none';
        }
    });

    // 複製回饋功能
    copyFeedbackBtn.addEventListener('click', () => handleCopy(feedbackResult, '回饋'));

    // 程式碼評估功能
    evaluateCodeBtn.addEventListener('click', async function() {
        try {
            const code = studentCode.value.trim();
            const language = programmingLanguage.value;

            if (!code) {
                throw new Error('請輸入程式碼');
            }

            codeEvaluationResult.innerText = '正在評估程式碼...';
            copyCodeEvaluationBtn.style.display = 'none';

            const response = await fetch('/evaluate_code', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ studentCode: code, language: language }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            codeEvaluationResult.innerHTML = data.result.replace(/\n/g, '<br>');
            copyCodeEvaluationBtn.style.display = 'block';
        } catch (error) {
            console.error('Error:', error);
            codeEvaluationResult.innerHTML = `<span class="error">評估程式碼時發生錯誤：${error.message}</span>`;
            copyCodeEvaluationBtn.style.display = 'none';
        }
    });

    // 複製評估結果
    copyCodeEvaluationBtn.addEventListener('click', () => handleCopy(codeEvaluationResult, '評估結果'));

    // 出作業功能
    generateAssignmentBtn.addEventListener('click', async function() {
        try {
            const subject = document.getElementById('assignmentSubject').value.trim();
            const grade = document.getElementById('assignmentGrade').value.trim();
            const topic = document.getElementById('assignmentTopic').value.trim();
            const difficulty = document.getElementById('assignmentDifficulty').value;
            const language = assignmentLanguageSelect.value;
            const otherLanguage = language === 'other' ? assignmentOtherLanguageSpecify.value.trim() : '';

            if (!subject || !grade || !topic || !difficulty) {
                throw new Error('請填寫所有必要的作業資訊');
            }

            if (language === 'other' && !otherLanguage) {
                throw new Error('請指定其他語言');
            }

            assignmentResult.innerText = '正在生成作業...';
            copyAssignmentBtn.style.display = 'none';

            const response = await fetch('/generate_assignment', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    subject: subject,
                    grade: grade,
                    topic: topic,
                    difficulty: difficulty,
                    language: language,
                    otherLanguage: otherLanguage
                }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            assignmentResult.innerHTML = data.result.replace(/\n/g, '<br>');
            copyAssignmentBtn.style.display = 'block';
        } catch (error) {
            console.error('Error:', error);
            assignmentResult.innerHTML = `<span class="error">生成作業時發生錯誤：${error.message}</span>`;
            copyAssignmentBtn.style.display = 'none';
        }
    });

    // 複製作業功能
    copyAssignmentBtn.addEventListener('click', () => handleCopy(assignmentResult, '作業'));

    // 寫推薦函功能
    generateRecommendationLetterBtn.addEventListener('click', async function() {
        try {
            const studentName = studentNameInput.value.trim();
            const studentAchievements = studentAchievementsInput.value.trim();
            const recommendationPurpose = recommendationPurposeInput.value.trim();
            const relationshipWithStudent = relationshipWithStudentInput.value.trim();
            const language = recommendationLanguageSelect.value;
            const otherLanguage = language === 'other' ? otherLanguageSpecify.value.trim() : '';

            if (!studentName || !studentAchievements || !recommendationPurpose || !relationshipWithStudent) {
                throw new Error('請填寫所有必要的推薦函資訊');
            }

            if (language === 'other' && !otherLanguage) {
                throw new Error('請指定其他語言');
            }

            recommendationLetterResult.innerText = '正在生成推薦函...';
            copyRecommendationLetterBtn.style.display = 'none';

            const response = await fetch('/generate_recommendation_letter', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    studentName: studentName,
                    studentAchievements: studentAchievements,
                    recommendationPurpose: recommendationPurpose,
                    relationshipWithStudent: relationshipWithStudent,
                    language: language,
                    otherLanguage: otherLanguage
                }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            recommendationLetterResult.innerHTML = data.result.replace(/\n/g, '<br>');
            copyRecommendationLetterBtn.style.display = 'block';
        } catch (error) {
            console.error('Error:', error);
            recommendationLetterResult.innerHTML = `<span class="error">生成推薦函時發生錯誤：${error.message}</span>`;
            copyRecommendationLetterBtn.style.display = 'none';
        }
    });

    // 複製推薦函功能
    copyRecommendationLetterBtn.addEventListener('click', () => handleCopy(recommendationLetterResult, '推薦函'));

    // 添加一個測試函數
    window.testButtonStates = function() {
        console.log('Current button states:');
        [showGenerateQuestionsBtn, showFreeChatBtn, showLessonPlanBtn, showMindMapBtn, showTTestBtn, showDiscussionFeedbackBtn, showCodeEvaluationBtn, showAssignmentBtn, showRecommendationLetterBtn, showReadingComprehensionBtn].forEach(button => {
            console.log(`${button.id}: ${button.classList.contains('active')}`);
        });
    }

    const assignmentLanguageSelect = document.getElementById('assignmentLanguage');
    const assignmentOtherLanguageInput = document.getElementById('assignmentOtherLanguageInput');
    const assignmentOtherLanguageSpecify = document.getElementById('assignmentOtherLanguageSpecify');

    assignmentLanguageSelect.addEventListener('change', function() {
        if (this.value === 'other') {
            assignmentOtherLanguageInput.style.display = 'block';
        } else {
            assignmentOtherLanguageInput.style.display = 'none';
        }
    });

    const teachingMethodSelect = document.getElementById('teachingMethod');
    const customTeachingMethodGroup = document.getElementById('customTeachingMethodGroup');

    if (teachingMethodSelect && customTeachingMethodGroup) {
        teachingMethodSelect.addEventListener('change', function() {
            if (this.value === 'other') {
                customTeachingMethodGroup.style.display = 'block';
            } else {
                customTeachingMethodGroup.style.display = 'none';
            }
        });
    }

    // 生成閱讀測驗題組功能
    generateReadingComprehensionBtn.addEventListener('click', async function() {
        try {
            const topic = readingTopicInput.value.trim();
            const level = readingLevelInput.value;
            const language = readingLanguageSelect.value;

            if (!topic || !level) {
                throw new Error('請填寫所有必要的閱讀測驗題組資訊');
            }

            readingComprehensionResult.innerText = '正在生成閱讀測驗題組...';
            copyReadingComprehensionBtn.style.display = 'none';

            const response = await fetch('/generate_reading_comprehension', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    topic: topic,
                    level: level,
                    language: language === 'other' ? otherLanguageSpecify.value : language
                }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            readingComprehensionResult.innerHTML = data.result.replace(/\n/g, '<br>');
            copyReadingComprehensionBtn.style.display = 'block';
        } catch (error) {
            console.error('Error:', error);
            readingComprehensionResult.innerHTML = `<span class="error">生成閱讀測驗題組時發生錯誤：${error.message}</span>`;
            copyReadingComprehensionBtn.style.display = 'none';
        }
    });

    // 複製閱讀測驗題組
    copyReadingComprehensionBtn.addEventListener('click', function() {
        handleCopy(readingComprehensionResult, '閱讀測驗題組');
    });
});
