
  var a: array[1..10] of integer;
      i,j,k,b: integer;
begin
  for i:=1 to 10 do readln (a[i]);
  
  for i:=1 to 9 do 
  begin
    j:=i;
    for k:=i+1 to 10 do if a[j]<a[k] then j:=k;
    b:=a[j];
    a[j]:=a[i];
    a[i]:=b;
  end;

  for i:=1 to 10 do write (a[i]:8);
end.