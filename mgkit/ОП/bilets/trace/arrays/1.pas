
  var a: array[1..10] of integer;
      i: integer;
begin
  a[1]:=1;
  for i:=2 to 10 do a[i]:=a[i-1]+i mod 2;
  for i:=1 to 10 do write (a[i]:8);
end.