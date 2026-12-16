type pt=^t;
  t=record
  e: integer;
  n: pt;
end;
var
p,p2,p3: pt;
i: integer;
begin
  new (p);
  p^.e:=1;
  p^.n:=nil;
  p3:=p;
  for i:=2 to 3 do begin
    new (p2);
    p2^.e:=p^.e*3;
    p2^.n:=nil;
    p^.n:=p2;
    p:=p2;
  end;
  while (p3<>nil) do begin
    writeln (p3^.e);
    p3:=p3^.n;
  end;
end.
