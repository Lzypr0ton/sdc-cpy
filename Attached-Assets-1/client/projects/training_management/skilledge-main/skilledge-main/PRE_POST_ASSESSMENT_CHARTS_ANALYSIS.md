# Pre and Post Assessment Charts - Comprehensive Analysis

## 📊 Overview

The Training Management System implements sophisticated chart visualizations for pre and post assessment analysis using **Chart.js** library. The system provides multiple chart types to analyze training effectiveness, student performance, and learning outcomes.

---

## 🎯 Chart Types Implemented

### 1. **Improvement Rate Bar Chart**
- **Purpose**: Shows topic-wise improvement rates comparing pre vs post training
- **Chart Type**: Vertical Bar Chart (Chart.js)
- **Data Source**: Excel files uploaded for pre and post assessments
- **Formula**: `(Students Who Improved / Total Valid Students) × 100`

### 2. **IDI (Item Difficulty Index) Bar Chart**
- **Purpose**: Analyzes question difficulty and training effectiveness
- **Chart Type**: Clustered Bar Chart (Pre vs Post comparison)
- **Data Source**: Points columns from assessment Excel files
- **Formula**: `(Correct Answers / Total Students) × 100`

### 3. **Grouped Improvement Bar Chart**
- **Purpose**: Shows combined and date-wise improvement rates
- **Chart Type**: Vertical Bar Chart with color coding
- **Data Source**: Aggregated improvement data
- **Features**: Color-coded based on performance levels

---

## 🔧 Technical Implementation

### Chart.js Integration
```html
<!-- Chart.js CDN -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
```

### Data Flow Architecture
```
Excel Upload → Pandas Processing → Django Context → JSON → Chart.js → Visualization
```

---

## 📈 Chart 1: Improvement Rate Bar Chart

### Backend Processing (`views.py`)

#### 1. Data Preparation
```python
def pre_post_improvement_analysis(request, schedule_id):
    # Load Excel files
    pre_df = pd.read_excel(pre_upload.file.path)
    post_df = pd.read_excel(post_upload.file.path)
    
    # Find Pers No. column for student identification
    pers_no_col = None
    for col in pre_df.columns:
        if 'pers no' in col.lower():
            pers_no_col = col
            break
```

#### 2. Question Detection
```python
def detect_question_and_points_columns(columns):
    """Detect question and points columns using standardized naming convention"""
    questions = []
    points = []
    
    for col in columns:
        col_str = str(col).strip()
        if col_str.startswith('Que -'):
            questions.append(col)
        elif col_str.startswith('Points -'):
            points.append(col)
    
    return questions, points
```

#### 3. Data Merging
```python
# Merge pre and post on Pers No.
merged = pd.merge(
    pre_df[[pers_no_col] + matching_questions], 
    post_df[[pers_no_col] + matching_questions], 
    on=pers_no_col, 
    suffixes=('_pre', '_post')
)
```

#### 4. Improvement Rate Calculation
```python
improvement_rates = {}
for question in matching_questions:
    pre_scores = merged[f'{question}_pre']
    post_scores = merged[f'{question}_post']
    
    # Find valid entries (non-null in both pre and post)
    valid = pre_scores.notnull() & post_scores.notnull()
    
    # Count students who improved (post > pre)
    improvement_count = ((post_scores[valid] > pre_scores[valid])).sum()
    
    # Total students with valid data
    total_students = valid.sum()
    
    # Calculate improvement rate
    rate = (improvement_count / total_students * 100) if total_students > 0 else 0
    
    # Use the question text (without "Que -" prefix) as the key
    question_text = extract_question_text(question)
    improvement_rates[question_text] = round(rate, 2)
```

### Frontend Rendering (`feedback_analysis.html`)

#### 1. Data Serialization
```python
context = {
    'improvement_rates_json': json.dumps(improvement_rates),
    'show_improvement_chart': True,
    # ... other context data
}
```

#### 2. Chart.js Implementation
```javascript
try {
    const improvementRates = JSON.parse(
        document.getElementById('improvement-rates-json').textContent
    );
    const topics = Object.keys(improvementRates);
    const rates = Object.values(improvementRates);

    const ctx = document.getElementById('improvementBarChart').getContext('2d');
    const barChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: topics,
            datasets: [{
                label: 'Improvement Rate (%)',
                data: rates,
                backgroundColor: 'rgba(54, 162, 235, 0.7)',
                borderColor: 'rgba(54, 162, 235, 1)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false },
                title: {
                    display: true,
                    text: 'Topic-wise Improvement Rate (%)'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.parsed.y + '%';
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Improvement Rate (%)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Topic/Question'
                    },
                    ticks: {
                        autoSkip: false,
                        maxRotation: 60,
                        minRotation: 30
                    }
                }
            }
        }
    });
} catch (error) {
    console.error('Error creating improvement chart:', error);
}
```

---

## 📊 Chart 2: IDI (Item Difficulty Index) Bar Chart

### Backend Processing (`idi_views.py`)

#### 1. IDI Calculation
```python
def idi_analysis(request, schedule_id):
    # Calculate IDI for each question
    idi_data = {}
    
    for points_col in matching_points:
        # Get the corresponding question text for display
        question_text = extract_question_text(points_col.replace('Points -', 'Que -'))
        
        # Merge pre and post data for this specific question
        merged_question = pd.merge(
            pre_df[[pers_no_col, points_col]], 
            post_df[[pers_no_col, points_col]], 
            on=pers_no_col, suffixes=('_pre', '_post')
        )
        
        # Calculate Pre-test IDI
        pre_scores = merged_question[f'{points_col}_pre']
        pre_valid = pre_scores.notnull()
        pre_correct = (pre_scores[pre_valid] == 1).sum()  # Count students who scored 1 (correct)
        pre_total = pre_valid.sum()
        pre_idi = (pre_correct / pre_total * 100) if pre_total > 0 else 0
        
        # Calculate Post-test IDI
        post_scores = merged_question[f'{points_col}_post']
        post_valid = post_scores.notnull()
        post_correct = (post_scores[post_valid] == 1).sum()
        post_total = post_valid.sum()
        post_idi = (post_correct / post_total * 100) if post_total > 0 else 0
        
        # Store IDI data
        idi_data[question_text] = {
            'pre_idi': round(pre_idi, 2),
            'post_idi': round(post_idi, 2),
            'pre_correct': int(pre_correct),
            'pre_total': int(pre_total),
            'post_correct': int(post_correct),
            'post_total': int(post_total),
            'improvement': round(post_idi - pre_idi, 2)
        }
```

#### 2. Status Classification
```python
def get_idi_status(pre_idi, post_idi):
    if pre_idi < 50 and post_idi > 70:
        return 'effective'  # Green - Well taught
    elif pre_idi < 50 and post_idi < 50:
        return 'needs_work'  # Orange - Needs reinforcement
    elif pre_idi > 70 and post_idi > 70:
        return 'too_easy'  # Blue - Too basic
    elif pre_idi > 70 and post_idi < 60:
        return 'confusing'  # Red - Confusing training
    else:
        return 'neutral'  # Gray - Neutral
```

### Frontend Rendering (`idi_analysis.html`)

#### 1. Color Scheme Implementation
```javascript
const colorScheme = {
    'effective': { pre: 'rgba(255, 99, 132, 0.7)', post: 'rgba(54, 162, 235, 0.7)' },
    'needs_work': { pre: 'rgba(255, 159, 64, 0.7)', post: 'rgba(255, 205, 86, 0.7)' },
    'too_easy': { pre: 'rgba(75, 192, 192, 0.7)', post: 'rgba(153, 102, 255, 0.7)' },
    'confusing': { pre: 'rgba(255, 99, 132, 0.7)', post: 'rgba(255, 99, 132, 0.7)' },
    'neutral': { pre: 'rgba(201, 203, 207, 0.7)', post: 'rgba(201, 203, 207, 0.7)' }
};
```

#### 2. Clustered Bar Chart
```javascript
const idiChart = new Chart(ctx, {
    type: 'bar',
    data: {
        labels: questions,
        datasets: [
            {
                label: 'Pre-Test IDI (%)',
                data: preIdiValues,
                backgroundColor: preIdiValues.map((_, index) => 
                    colorScheme[statuses[index]].pre
                ),
                borderColor: preIdiValues.map((_, index) => 
                    colorScheme[statuses[index]].pre.replace('0.7', '1')
                ),
                borderWidth: 1
            },
            {
                label: 'Post-Test IDI (%)',
                data: postIdiValues,
                backgroundColor: postIdiValues.map((_, index) => 
                    colorScheme[statuses[index]].post
                ),
                borderColor: postIdiValues.map((_, index) => 
                    colorScheme[statuses[index]].post.replace('0.7', '1')
                ),
                borderWidth: 1
            }
        ]
    },
    options: {
        responsive: true,
        plugins: {
            title: {
                display: true,
                text: 'Item Difficulty Index (IDI) - Pre vs Post Test'
            },
            tooltip: {
                callbacks: {
                    label: function(context) {
                        const question = questions[context.dataIndex];
                        const data = idiData[question];
                        if (context.dataset.label === 'Pre-Test IDI (%)') {
                            return `Pre-Test: ${context.parsed.y}% (${data.pre_correct}/${data.pre_total} students)`;
                        } else {
                            return `Post-Test: ${context.parsed.y}% (${data.post_correct}/${data.post_total} students)`;
                        }
                    }
                }
            }
        },
        scales: {
            y: {
                beginAtZero: true,
                max: 100,
                title: {
                    display: true,
                    text: 'IDI (%)'
                }
            },
            x: {
                title: {
                    display: true,
                    text: 'Questions/Topics'
                },
                ticks: {
                    autoSkip: false,
                    maxRotation: 60,
                    minRotation: 30
                }
            }
        }
    }
});
```

---

## 📊 Chart 3: Grouped Improvement Bar Chart

### Backend Processing
```python
# Grouped improvement calculation
grouped_improvement = {
    'Combined': {
        'rate': overall_improvement_rate,
        'valid_students': total_valid_students
    },
    # Date-wise groups
    '2024-01-15': {
        'rate': date_specific_rate,
        'valid_students': date_valid_students
    }
}
```

### Frontend Rendering
```javascript
const groupedBarChart = new Chart(ctx2, {
    type: 'bar',
    data: {
        labels: groupLabels,
        datasets: [{
            label: 'Improvement Rate (%)',
            data: rates,
            backgroundColor: barColors,  // Color-coded based on performance
            borderColor: borderColors,
            borderWidth: 1
        }]
    },
    options: {
        responsive: true,
        plugins: {
            legend: { display: false },
            title: {
                display: true,
                text: 'Total Points Improvement Rate (Combined & Date-wise)'
            },
            tooltip: {
                callbacks: {
                    label: function(context) {
                        const idx = context.dataIndex;
                        return `${context.parsed.y}% (Valid Students: ${validCounts[idx]})`;
                    }
                }
            }
        },
        scales: {
            y: {
                beginAtZero: true,
                max: 100,
                title: {
                    display: true,
                    text: 'Improvement Rate (%)'
                }
            },
            x: {
                title: {
                    display: true,
                    text: 'Group (Combined/Date)'
                },
                ticks: {
                    autoSkip: false,
                    maxRotation: 60,
                    minRotation: 30
                }
            }
        }
    }
});
```

---

## 🎨 Chart Customization Features

### 1. **Color Coding System**
```javascript
// Performance-based color coding
const barColors = rates.map(rate => {
    if (rate < 35) return 'rgba(220, 53, 69, 0.85)';  // Red - Poor
    if (rate <= 50) return 'rgba(255, 193, 7, 0.85)'; // Amber - Moderate
    return 'rgba(40, 167, 69, 0.85)';                 // Green - Good
});
```

### 2. **Interactive Tooltips**
```javascript
tooltip: {
    callbacks: {
        label: function(context) {
            const question = questions[context.dataIndex];
            const data = idiData[question];
            return `Pre-Test: ${context.parsed.y}% (${data.pre_correct}/${data.pre_total} students)`;
        }
    }
}
```

### 3. **Responsive Design**
```javascript
options: {
    responsive: true,
    scales: {
        x: {
            ticks: {
                autoSkip: false,
                maxRotation: 60,
                minRotation: 30
            }
        }
    }
}
```

---

## 📥 Export Functionality

### 1. **Excel Export**
```javascript
document.getElementById('downloadIdiTable').onclick = function() {
    const wsData = [['Question', 'Pre-Test IDI (%)', 'Post-Test IDI (%)', 'Pre Correct', 'Pre Total', 'Post Correct', 'Post Total', 'Improvement']];
    Object.keys(idiData).forEach(q => {
        const d = idiData[q];
        wsData.push([q, d.pre_idi, d.post_idi, d.pre_correct, d.pre_total, d.post_correct, d.post_total, d.improvement]);
    });
    const ws = XLSX.utils.aoa_to_sheet(wsData);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'IDI');
    XLSX.writeFile(wb, 'idi_analysis.xlsx');
};
```

### 2. **Chart Image Export**
```javascript
document.getElementById('downloadIdiChart').onclick = function() {
    const idiChartCanvas = document.getElementById('idiChart');
    const link = document.createElement('a');
    link.href = idiChartCanvas.toDataURL('image/png');
    link.download = 'idi_chart.png';
    link.click();
};
```

---

## 🔄 Data Processing Pipeline

### 1. **File Upload & Storage**
```python
# Excel files stored in FeedbackExcelUpload model
pre_upload = FeedbackExcelUpload.objects.filter(
    training=training, 
    schedule=schedule, 
    category='pre'
).order_by('-uploaded_at').first()
```

### 2. **Data Extraction**
```python
# Pandas processing
pre_df = pd.read_excel(pre_upload.file.path)
post_df = pd.read_excel(post_upload.file.path)

# Column detection
pers_no_col = find_pers_no_column(pre_df.columns)
questions, points = detect_question_and_points_columns(pre_df.columns)
```

### 3. **Data Validation**
```python
# Student matching
pre_df[pers_no_col] = pre_df[pers_no_col].astype(str)
post_df[pers_no_col] = post_df[pers_no_col].astype(str)

# Valid data filtering
valid = pre_scores.notnull() & post_scores.notnull()
```

### 4. **Calculation & Aggregation**
```python
# Improvement rate calculation
improvement_count = ((post_scores[valid] > pre_scores[valid])).sum()
total_students = valid.sum()
rate = (improvement_count / total_students * 100) if total_students > 0 else 0
```

### 5. **JSON Serialization**
```python
# Context preparation
context = {
    'improvement_rates_json': json.dumps(improvement_rates),
    'idi_data_json': json.dumps(idi_data),
    'show_improvement_chart': True,
    'show_idi_chart': True
}
```

### 6. **Frontend Rendering**
```javascript
// Data parsing
const improvementRates = JSON.parse(
    document.getElementById('improvement-rates-json').textContent
);

// Chart creation
const barChart = new Chart(ctx, {
    type: 'bar',
    data: { /* chart data */ },
    options: { /* chart options */ }
});
```

---

## 🎯 Key Features

### 1. **Real-time Data Processing**
- Excel file upload and immediate processing
- Pandas-based data manipulation
- Automatic column detection and matching

### 2. **Interactive Visualizations**
- Hover tooltips with detailed information
- Color-coded performance indicators
- Responsive design for different screen sizes

### 3. **Export Capabilities**
- Excel export with detailed data
- PNG image export of charts
- Comprehensive data tables

### 4. **Error Handling**
```javascript
try {
    // Chart creation code
} catch (error) {
    console.error('Error creating chart:', error);
    console.log('Raw data:', document.getElementById('data-element').getAttribute('data-json'));
}
```

### 5. **Performance Optimization**
- Efficient data merging and processing
- Lazy loading of chart components
- Optimized JSON serialization

---

## 📊 Chart Configuration Options

### Chart.js Options
```javascript
options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
        legend: { display: true/false },
        title: { display: true, text: 'Chart Title' },
        tooltip: { /* custom tooltip configuration */ }
    },
    scales: {
        y: { /* y-axis configuration */ },
        x: { /* x-axis configuration */ }
    }
}
```

### Color Schemes
- **Performance-based**: Red (poor) → Amber (moderate) → Green (good)
- **Status-based**: Different colors for different training effectiveness levels
- **Transparency**: Alpha channel for visual appeal

---

## 🔧 Technical Requirements

### Backend Dependencies
```python
import pandas as pd
import json
import re
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
```

### Frontend Dependencies
```html
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
```

### Data Format Requirements
- Excel files with standardized column naming (`Que -`, `Points -`)
- Pers No. column for student identification
- Numeric scores for calculations

---

## 🎯 Summary

The pre and post assessment chart system provides:

1. **Comprehensive Analysis**: Multiple chart types for different insights
2. **Interactive Visualizations**: User-friendly Chart.js implementations
3. **Data Export**: Excel and image export capabilities
4. **Performance Indicators**: Color-coded results for quick assessment
5. **Scalable Architecture**: Efficient data processing pipeline
6. **Error Handling**: Robust error management and debugging

The system successfully transforms raw Excel assessment data into meaningful visual insights that help training administrators evaluate training effectiveness and identify areas for improvement.

---

*Analysis Completed: December 2024*
*Chart Types: 3 (Improvement Rate, IDI, Grouped Improvement)*
*Technology: Chart.js, Pandas, Django*
*Export Formats: Excel, PNG* 