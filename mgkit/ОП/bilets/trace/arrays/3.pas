
  var a: array[1..5,1..5] of integer;
      i,j,k: integer;
begin
  k:=1;
  for i:=1 to 5 do begin for j:=1 to 5 do begin a[i,j]:=k;k:=k+1;end;k:=1;end;
  for i:=1 to 5 do begin for j:=1 to 5 do write (a[i,j]:5);writeln end
end.