(function(){
  function serialize(form){
    var data = {}; var fd = new FormData(form);
    fd.forEach(function(v,k){ if(data[k]!==undefined){ if(!Array.isArray(data[k])) data[k]=[data[k]]; data[k].push(v);} else {data[k]=v;} });
    return data;
  }
  function deserialize(form, data){
    if(!data) return;
    Object.keys(data).forEach(function(k){
      var input = form.querySelector('[name="'+k+'"]');
      if(!input) return;
      var val = data[k];
      if(input.type === 'radio' || input.type === 'checkbox'){
        var els = form.querySelectorAll('[name="'+k+'"]');
        els.forEach(function(el){ el.checked = Array.isArray(val) ? val.includes(el.value) : (el.value==val); });
      } else if (input.tagName === 'SELECT' && input.multiple && Array.isArray(val)) {
        Array.from(input.options).forEach(function(opt){ opt.selected = val.includes(opt.value); });
      } else {
        input.value = val;
      }
    });
  }
  function getKey(){
    // Use phone when available else per-step key
    var phoneInput = document.querySelector('input[name="phone"]');
    var phone = phoneInput && phoneInput.value ? phoneInput.value.trim() : 'unknown';
    var step = (window.TRACKER_WIZ_STEP||'S');
    return 'customer_draft_'+phone+'_step_'+step;
  }
  function autoSave(){
    var form = document.querySelector('form[id^="wizard-step"]'); if(!form) return;
    var key = getKey(); var data = serialize(form);
    try{ localStorage.setItem(key, JSON.stringify(data)); }catch(e){}
  }
  function loadDraft(){
    var form = document.querySelector('form[id^="wizard-step"]'); if(!form) return;
    try{
      var key = getKey(); var raw = localStorage.getItem(key);
      if(raw){ var data = JSON.parse(raw); deserialize(form, data); }
    }catch(e){}
  }
  function clearAllDrafts(){
    Object.keys(localStorage).forEach(function(k){ if(k.startsWith('customer_draft_')) localStorage.removeItem(k); });
  }

  document.addEventListener('input', function(e){
    if(e.target && e.target.closest('form[id^="wizard-step"]')) autoSave();
  });
  document.addEventListener('DOMContentLoaded', function(){
    loadDraft();
    var submit = document.querySelector('form[id^="wizard-step"] button[type="submit"]');
    if(submit){ submit.addEventListener('click', function(){ setTimeout(autoSave, 0); }); }
    // On review page after submission we expect redirect; leave drafts; server may clear
  });

  window.TRACKER_CLEAR_DRAFTS = clearAllDrafts;
})();
