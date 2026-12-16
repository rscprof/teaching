
  var a: array[1..10] of integer;
  b,i: integer;
begin
  readln (b);
  i:=0;
  while b<>0 do 
  begin
    i:=i+1;a[i]:=b mod 10;b:=b div 10;
  end;
  while i>0 do 
  begin
    write (a[i]);i:=i-1;
  end;
end.