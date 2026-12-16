
  var a: array[1..5,1..5] of integer;
      i,j,k: integer;
begin
  k:=0;
  for i:=1 to 5 do for j:=1 to 5 do
     a[i,j]:=(abs(i-3)*abs(j-3)+1) mod 3 mod 2;
  for i:=1 to 5 do begin for j:=1 to 5 do write (a[i,j]);writeln end
end.
