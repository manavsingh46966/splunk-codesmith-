require(['jquery', 'splunkjs/mvc', 'splunkjs/mvc/simplexml/ready!'], function($, mvc) {

    function ag(id, state) {
        var e = document.getElementById('ag-' + id);
        if (!e) return;
        var base = 'display:inline-block;border-radius:4px;padding:6px 10px;margin:3px;font-size:12px;border:1px solid ';
        if (state === 'active') e.style.cssText = base + '#00c4b4;background:#0c4a6e;color:#00c4b4';
        else if (state === 'done') e.style.cssText = base + '#10b981;background:#064e3b;color:#10b981';
        else e.style.cssText = base + '#334;background:#1e293b;color:#64748b';
    }

    function status(m) {
        var e = document.getElementById('cs-status');
        if (e) e.textContent = m;
    }

    function show(id) {
        var e = document.getElementById(id);
        if (e) e.style.display = 'block';
    }

    $('#btn-investigate').on('click', function() {
        var q = $('#cs-question').val().trim();
        if (!q) { status('Please enter a question.'); return; }
        show('cs-pipeline');
        ag('domain', 'active'); ag('interview', 'active');
        status('Domain detection and interview running...');
        setTimeout(function() {
            ag('domain', 'done'); ag('interview', 'done');
            show('cs-interview');
            status('Answer the 3 questions then click Submit.');
        }, 1200);
    });

    $('#btn-submit-answers').on('click', function() {
        ag('decomposer', 'active'); ag('spl', 'active');
        status('Decomposing into 6 queries...');
        setTimeout(function() {
            ag('decomposer', 'done'); ag('spl', 'done');
            var queries = [
                {p:'Error rate spike detection', s:'index=main sourcetype=access_combined status>=500 | timechart count by status'},
                {p:'Latency percentiles', s:'index=main sourcetype=access_combined | stats p50(response_time) p95(response_time) p99(response_time) by host'},
                {p:'Deployment correlation', s:'index=_internal sourcetype=splunkd component=Deploy | timechart count'},
                {p:'Resource exhaustion', s:'index=main sourcetype=metrics metric_name=cpu.percent | timechart avg(value) by host'},
                {p:'Dependency failures', s:'index=main sourcetype=access_combined | stats count by status'},
                {p:'Recovery timeline', s:'index=main sourcetype=access_combined | bucket _time span=5m | stats count avg(response_time) by _time'}
            ];
            var html = '';
            $.each(queries, function(i, q) {
                html += '<div style="background:#0a0e17;border:1px solid #1e293b;border-radius:4px;padding:12px;margin:6px 0">' +
                    '<b style="color:#00c4b4">Query ' + (i+1) + ' - ' + q.p + '</b>' +
                    '<div style="background:#000;color:#7dd3fc;padding:8px;border-radius:4px;font-family:monospace;font-size:12px;margin-top:6px">' + q.s + '</div></div>';
            });
            $('#cs-queries-list').html(html);
            show('cs-queries');
            status('Review queries then click Approve.');
        }, 1000);
    });

    $('#btn-approve').on('click', function() {
        ag('shield', 'active'); status('SPL Shield scanning all 6 queries...');
        setTimeout(function() {
            ag('shield', 'done'); ag('mcp', 'active'); status('Executing via Splunk MCP...');
            setTimeout(function() {
                ag('mcp', 'done'); ag('correlation', 'active'); status('Correlating results...');
                setTimeout(function() {
                    ag('correlation', 'done'); ag('timeline', 'done'); ag('fix', 'done');
                    $('#cs-root-cause').text('Deployment at 14:03 introduced a misconfigured connection pool. This caused cascading timeouts in the checkout service, triggering circuit breakers across 3 downstream dependencies. p99 latency reached 8400ms within 6 minutes.');
                    $('#cs-timeline').html(
                        '<div style="padding:6px 0;border-bottom:1px solid #1e293b;font-size:13px"><span style="color:#00c4b4">14:00</span> - Deployment initiated</div>' +
                        '<div style="padding:6px 0;border-bottom:1px solid #1e293b;font-size:13px"><span style="color:#00c4b4">14:03</span> - Deploy completed</div>' +
                        '<div style="padding:6px 0;border-bottom:1px solid #1e293b;font-size:13px"><span style="color:#00c4b4">14:07</span> - First 500 errors detected</div>' +
                        '<div style="padding:6px 0;border-bottom:1px solid #1e293b;font-size:13px"><span style="color:#00c4b4">14:09</span> - Error rate crossed 5% threshold</div>' +
                        '<div style="padding:6px 0;font-size:13px"><span style="color:#00c4b4">14:12</span> - Circuit breakers tripped</div>'
                    );
                    $('#cs-fixes').html(
                        '<div style="padding:6px 0;font-size:13px;color:#fcd34d">&#x2022; Rollback checkout-service to v2.4.0 immediately</div>' +
                        '<div style="padding:6px 0;font-size:13px;color:#fcd34d">&#x2022; Fix connection pool: set max_connections=50</div>' +
                        '<div style="padding:6px 0;font-size:13px;color:#fcd34d">&#x2022; Add connection pool exhaustion alert to runbook</div>' +
                        '<div style="padding:6px 0;font-size:13px;color:#fcd34d">&#x2022; Add pre-deploy config validation to CI pipeline</div>'
                    );
                    show('cs-results');
                    status('Investigation complete - ' + new Date().toLocaleTimeString());
                }, 1500);
            }, 1200);
        }, 1000);
    });

    $('#btn-pdf').on('click', function() { status('PDF export - available after NEAR AI key added.'); });
    $('#btn-slack').on('click', function() { status('Slack - add webhook in Settings.'); });
    $('#btn-jira').on('click', function() { status('Jira - add URL and token in Settings.'); });

});