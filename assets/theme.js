/* 旧デザインのページの箱を、共通デザインに合わせて角丸にする（見た目だけ。中身は変えない） */
(function(){
  function hasBox(cs){
    var bg=cs.backgroundColor, b=0;
    ['Top','Right','Bottom','Left'].forEach(function(s){if(parseFloat(cs['border'+s+'Width'])>0&&cs['border'+s+'Style']!=='none')b++;});
    var filled=bg&&bg!=='transparent'&&!/rgba\(\d+, \d+, \d+, 0\)/.test(bg);
    return {filled:filled,borders:b};
  }
  function run(){
    var bodyBg=getComputedStyle(document.body).backgroundColor;
    var els=document.querySelectorAll('body.lg main *:not(svg *), body.lg header *:not(svg *), body.lg section *:not(svg *), body.lg footer *:not(svg *)');
    for(var i=0;i<els.length;i++){
      var el=els[i], tag=el.tagName;
      if(/^(TD|TH|TR|TBODY|THEAD|TABLE|LI|SPAN|B|STRONG|I|EM|CODE|PRE|SVG|IMG|INPUT|BR|P|H1|H2|H3|H4|H5|H6|DT|DD|HR)$/.test(tag))continue;
      var cs=getComputedStyle(el);
      if(parseFloat(cs.borderTopLeftRadius)>=8)continue;
      if(cs.position==='absolute'||cs.position==='fixed'||cs.position==='sticky')continue;
      var w=el.offsetWidth,h=el.offsetHeight;
      if(w<24||h<16)continue;
      var x=hasBox(cs);
      if(x.borders<3&&!(x.filled&&cs.backgroundColor!==bodyBg))continue;
      el.classList.add(h<44&&w<260?'rounded-sm':'rounded-lg');
    }
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',run);else run();
})();
