// Gráfico SVG local: no necesita internet ni bibliotecas externas.
(() => {
    const source = document.getElementById('grafico-datos');
    const target = document.getElementById('grafico-demanda');
    if (!source || !target) return;
    let data;
    try { data = JSON.parse(source.textContent); } catch { return; }
    const { semanas, demanda, capacidad } = data;
    if (!semanas.length) return;
    const ns = 'http://www.w3.org/2000/svg';
    const W = 820, H = 300, left = 75, right = 25, top = 20, bottom = 47;
    const width = W - left - right, height = H - top - bottom;
    const max = Math.max(1, ...demanda, ...capacidad) * 1.1;
    const x = i => left + i * width / Math.max(1, semanas.length - 1);
    const y = v => top + height * (1 - v / max);
    const number = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 2, notation: 'compact' });
    function make(tag, attrs, value, parent) {
        const node = document.createElementNS(ns, tag);
        Object.entries(attrs).forEach(([key, val]) => node.setAttribute(key, val));
        if (value !== undefined) node.textContent = value;
        if (parent) parent.appendChild(node);
        return node;
    }
    const svg = make('svg', {viewBox:`0 0 ${W} ${H}`, 'aria-hidden':'true'}, undefined, target);
    for (let i=0; i<=4; i++) {
        const value=max*i/4, pos=y(value);
        make('line',{x1:left,x2:W-right,y1:pos,y2:pos,stroke:'#e0ebe5'},undefined,svg);
        make('text',{x:left-9,y:pos+4,'text-anchor':'end',fill:'#526961','font-size':12},number.format(value),svg);
    }
    const step=Math.max(1,Math.ceil((semanas.length-1)/10));
    semanas.forEach((week,i)=>{
        if(i%step===0 || i===semanas.length-1) make('text',{x:x(i),y:H-27,'text-anchor':'middle',fill:'#526961','font-size':12},week,svg);
    });
    make('text',{x:left+width/2,y:H-5,'text-anchor':'middle',fill:'#526961','font-size':12},'Semanas transcurridas',svg);
    make('text',{x:14,y:top+height/2,transform:`rotate(-90 14 ${top+height/2})`,'text-anchor':'middle',fill:'#526961','font-size':12},'Solicitudes / cupos',svg);
    const points = series => series.map((v,i)=>`${x(i)},${y(v)}`).join(' ');
    make('polyline',{points:points(capacidad),fill:'none',stroke:'#a66b12','stroke-width':2,'stroke-dasharray':'7 5'},undefined,svg);
    make('polyline',{points:points(demanda),fill:'none',stroke:'#147d70','stroke-width':3,'stroke-linejoin':'round'},undefined,svg);
    demanda.forEach((v,i)=>{
        const dot=make('circle',{cx:x(i),cy:y(v),r:3.5,fill:'#147d70',stroke:'#fff','stroke-width':1},undefined,svg);
        make('title',{},`Semana ${semanas[i]}: ${number.format(v)} solicitudes estimadas`,dot);
    });
})();
