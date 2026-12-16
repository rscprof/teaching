
  var a: array[1..6,1..6] of integer;
      i,j,k: integer;
begin
  k:=0;
  for i:=1 to 3 do begin 
    for j:=1 to 6 do begin k:=k+1;a[2*i-1,j]:=k;end;
    for j:=6 downto 1 do begin k:=k+1;a[2*i,j]:=k;end;
  end;
  for i:=1 to 6 do begin for j:=1 to 6 do write (a[i,j]:5);writeln end
end.