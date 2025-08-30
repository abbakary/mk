(function(){
  function fetchJSON(url){return fetch(url,{headers:{'X-Requested-With':'XMLHttpRequest'}}).then(r=>{if(!r.ok) throw new Error(r.statusText); return r.json();});}
  function hasApex(){return typeof window!=='undefined' && window.ApexCharts;}

  function drawAreaChart(elId, series){
    if(!hasApex()) return; var el=document.getElementById(elId); if(!el) return;
    var chart=new ApexCharts(el,{ chart:{type:'area',height:300,toolbar:{show:false}},series:series,dataLabels:{enabled:false},stroke:{curve:'smooth'},xaxis:{type:'datetime'},colors:['#7366ff','#f8d62b'],fill:{type:'gradient',gradient:{shadeIntensity:1,opacityFrom:0.4,opacityTo:0.1}}});
    chart.render();
  }
  function drawSpark(elId, data, color){
    if(!hasApex()) return; var el=document.getElementById(elId); if(!el) return;
    var chart=new ApexCharts(el,{chart:{type:'area',height:120,sparkline:{enabled:true}},series:[{data:data}],colors:[color||'#7366ff'],stroke:{curve:'smooth'},fill:{opacity:0.3}});
    chart.render();
  }
  function drawDonut(elId, labels, values, colors){
    if(!hasApex()) return; var el=document.getElementById(elId); if(!el) return;
    var chart=new ApexCharts(el,{chart:{type:'donut',height:320},labels:labels,series:values,colors:colors||['#7366ff','#f8d62b','#54ba4a','#dfe2e6'],legend:{position:'bottom'}});
    chart.render();
  }

  function toSeriesPoints(list){
    return (list||[]).map(function(p){return {x:p.x||p.day||p.date, y:p.y||p.total||0};});
  }

  function fallbackStatusCounts(){
    var counts={pending:0,in_progress:0,completed:0,other:0};
    document.querySelectorAll('.latest-orders tbody tr .badge span').forEach(function(n){
      var s=(n.textContent||'').toLowerCase();
      if(s.includes('pending')) counts.pending++;
      else if(s.includes('progress')) counts.in_progress++;
      else if(s.includes('completed')||s.includes('delivered')) counts.completed++;
      else counts.other++;
    });
    return counts;
  }

  function init(){
    // Main orders area chart
    fetchJSON('/api/dashboard/orders-series/').then(function(data){
      var orders = toSeriesPoints(data.series||[]);
      drawAreaChart('saleschart',[{name:'Orders', data: orders}]);
      // small sparklines reuse truncated data
      drawSpark('revenue', orders.map(function(p){return p.y;}), '#f8d62b');
      drawSpark('totalOrder', orders.map(function(p){return p.y;}), '#7366ff');
    }).catch(function(){ /* silent */ });

    // Status donut
    fetchJSON('/api/dashboard/status-breakdown/').then(function(d){
      var labels=['Pending','In Progress','Completed','Others'];
      var values=[d.pending||0,d.in_progress||0,d.completed||0,d.other||0];
      drawDonut('revenueproduct', labels, values);
    }).catch(function(){
      var c=fallbackStatusCounts();
      drawDonut('revenueproduct',['Pending','In Progress','Completed','Others'],[c.pending,c.in_progress,c.completed,c.other]);
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
