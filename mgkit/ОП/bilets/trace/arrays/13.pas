
  var a: array[1..10] of integer;
  b,i,j: integer;
begin
  readln (b);
  i:=0;
  while b<>0 do 
  begin
    i:=i+1;a[i]:=b mod 10;b:=b div 10;
  end;
  b:=0;
  for j:=1 to i do b:=b+a[j];
  writeln (b);
end.