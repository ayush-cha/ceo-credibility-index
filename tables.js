function fitTables(){
  document.querySelectorAll('table:not([aria-label="Company rankings"],#matrix)').forEach(table=>{
    const titles=Array.from(table.querySelectorAll('thead th'),h=>h.textContent);
    if(!titles.length)return;
    table.classList.add('compact');
    table.querySelectorAll('tbody tr').forEach(row=>Array.from(row.cells).forEach((cell,i)=>{
      cell.dataset.title=titles[i]||'';
    }));
  });
}
