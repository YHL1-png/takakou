/**
 * ==================================================================
 *  Takakou ECharts 图表封装
 * ==================================================================
 *  封装三个渲染函数：技能树图、能力雷达图、知识点掌握度柱状图。
 *  ECharts 通过 CDN 引入，在 HTML 页面中加载。
 * ==================================================================
 */

// ------------------------------------------------------------------
// 渲染技能树图（ECharts tree 类型）
// ------------------------------------------------------------------
function renderSkillTree(data, container) {
    /**
     * 渲染技能树图。
     * @param data: 后端返回的技能树JSON（递归嵌套结构）
     * @param container: DOM容器元素或ID
     * 叶子节点按掌握状态着色：已掌握→粉、学习中→蓝、未学习→灰
     */
    const chart = echarts.init(typeof container === 'string' ? document.getElementById(container) : container);
    const option = {
        tooltip: {
            trigger: 'item',
            triggerOn: 'mousemove',
            formatter: function(params) {
                const d = params.data;
                let html = `<b>${d.name}</b>`;
                if (d.desc) html += `<br/><span style="color:#9499A0">${d.desc}</span>`;
                if (d.status) html += `<br/>状态：${d.status}`;
                if (d.progress !== undefined) html += `（进度${d.progress}%）`;
                return html;
            }
        },
        series: [{
            type: 'tree',
            data: data,
            top: '5%',
            left: '10%',
            bottom: '5%',
            right: '20%',
            symbolSize: 12,
            orient: 'TB',       // 纵向布局（Top to Bottom）
            label: {
                position: 'top',
                verticalAlign: 'middle',
                align: 'center',
                fontSize: 13,
                color: '#18191C'
            },
            leaves: {
                label: {
                    position: 'bottom',
                    verticalAlign: 'middle',
                    align: 'center'
                }
            },
            emphasis: { focus: 'descendant' },
            expandAndCollapse: true,
            animationDuration: 550,
            animationDurationUpdate: 750,
            lineStyle: { color: '#E3E5E7', width: 1.5 }
        }]
    };
    chart.setOption(option);
    // 返回图表实例，便于绑定点击事件
    return chart;
}

// ------------------------------------------------------------------
// 渲染能力雷达图（ECharts radar 类型）
// ------------------------------------------------------------------
function renderRadar(data, container) {
    /**
     * 渲染能力雷达图。
     * @param data: 能力维度数据 {编程基础:60, 数据库:50, ...}
     * @param container: DOM容器元素或ID
     */
    const chart = echarts.init(typeof container === 'string' ? document.getElementById(container) : container);
    // 分离指标名与数值（排除"总分"键）
    const indicators = [];
    const values = [];
    for (const [key, val] of Object.entries(data)) {
        if (key !== '总分') {
            indicators.push({ name: key, max: 100 });
            values.push(val);
        }
    }
    const option = {
        tooltip: { trigger: 'item' },
        radar: {
            indicator: indicators,
            shape: 'polygon',
            splitNumber: 5,
            axisName: { color: '#18191C', fontSize: 13 },
            splitLine: { lineStyle: { color: '#E3E5E7' } },
            splitArea: { areaStyle: { color: ['rgba(251,114,153,0.02)', 'rgba(0,161,214,0.02)'] } },
            axisLine: { lineStyle: { color: '#E3E5E7' } }
        },
        series: [{
            type: 'radar',
            data: [{
                value: values,
                name: '能力评估',
                areaStyle: { color: 'rgba(251,114,153,0.2)' },
                lineStyle: { color: '#FB7299', width: 2 },
                itemStyle: { color: '#FB7299' }
            }]
        }]
    };
    chart.setOption(option);
    return chart;
}

// ------------------------------------------------------------------
// 渲染知识点掌握度柱状图（ECharts bar 类型）
// ------------------------------------------------------------------
function renderBar(data, container) {
    /**
     * 渲染知识点掌握度柱状图。
     * @param data: {categories: ['知识点1',...], values: [80, 60,...]}
     * @param container: DOM容器元素或ID
     */
    const chart = echarts.init(typeof container === 'string' ? document.getElementById(container) : container);
    const option = {
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                return `${params[0].name}<br/>掌握度：${params[0].value}%`;
            }
        },
        grid: { left: '3%', right: '5%', bottom: '10%', top: '10%', containLabel: true },
        xAxis: {
            type: 'category',
            data: data.categories,
            axisLabel: {
                rotate: 30,
                color: '#9499A0',
                fontSize: 12
            },
            axisLine: { lineStyle: { color: '#E3E5E7' } }
        },
        yAxis: {
            type: 'value',
            max: 100,
            axisLabel: { color: '#9499A0', formatter: '{value}%' },
            splitLine: { lineStyle: { color: '#E3E5E7' } }
        },
        series: [{
            type: 'bar',
            data: data.values,
            barWidth: '50%',
            itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: '#00A1D6' },
                    { offset: 1, color: '#23ade5' }
                ]),
                borderRadius: [6, 6, 0, 0]
            },
            label: {
                show: true,
                position: 'top',
                formatter: '{c}%',
                color: '#00A1D6',
                fontSize: 12
            }
        }]
    };
    chart.setOption(option);
    return chart;
}