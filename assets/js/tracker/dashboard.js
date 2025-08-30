(function(){
  function $(sel){return document.querySelector(sel);} 
  function fetchJSON(url){return fetch(url, {headers:{'X-Requested-With':'XMLHttpRequest'}}).then(r=>r.json());}

  function updateKPIs(){
    fetchJSON('/api/dashboard/metrics/').then(data=>{
      var el1 = document.getElementById('kpi-active-orders'); if(el1) el1.textContent = data.active_orders;
      var el2 = document.getElementById('kpi-completed-today'); if(el2) el2.textContent = data.completed_today;
      var el3 = document.getElementById('kpi-customers'); if(el3) el3.textContent = data.total_customers;
    }).catch(()=>{});
  }

  function renderOrdersOverview(){
    fetchJSON('/api/dashboard/orders-series/').then(data=>{
      var series = [{name:'Orders', data: data.series || []}];
      var options = {
        chart: { type: 'area', height: 300, toolbar: {show:false} },
        series: series,
        dataLabels: { enabled:false },
        xaxis: { type:'datetime' },
        colors: ['#7366ff'],
        fill: { type:'gradient', gradient: { shadeIntensity:1, opacityFrom:0.4, opacityTo:0.1 } }
      };
      var el = document.querySelector('#ordersOverviewChart');
      if (el && window.ApexCharts) {
        var chart = new ApexCharts(el, options); chart.render();
      }
    }).catch(()=>{});
  }

  function renderStatusPie(){
    // derive from DOM table as a fallback
    var counts = {pending:0,in_progress:0,completed:0,other:0};
    var rows = document.querySelectorAll('table.latest-orders tbody tr');
    rows.forEach(function(r){
      var s = (r.querySelector('.badge span')||{}).textContent||'';
      var key = 'other';
      if(/Pending/i.test(s)) key='pending';
      else if(/In Progress/i.test(s)) key='in_progress';
      else if(/Completed|Delivered/i.test(s)) key='completed';
      counts[key]++;
    });
    var options = {
      chart:{ type:'donut', height: 320 },
      labels:['Pending','In Progress','Completed','Others'],
      series:[counts.pending, counts.in_progress, counts.completed, counts.other],
      colors:['#7366ff','#f8d62b','#54ba4a','#dfe2e6'],
      legend:{ position:'bottom' }
    };
    var el = document.querySelector('#statusBreakdownPie');
    if (el && window.ApexCharts) { var chart = new ApexCharts(el, options); chart.render(); }
  }

  document.addEventListener('DOMContentLoaded', function(){
    updateKPIs();
    renderOrdersOverview();
    renderStatusPie();
  });
})();
