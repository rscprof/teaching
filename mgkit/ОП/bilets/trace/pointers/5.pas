Что выведет следующая программа на экран?
\begin{lstlisting}
   type pinteger=^integer;
    var p: pinteger;
        p2,p3: ^pinteger;    
       a,b: integer;
begin
  a:=2;
  p:=@a;
  p3:=@p;
  p2:=p3;  
  b:=4;
  p3^^:=p2^^*10+p^;
  p:=@b;
  p3^^:=p^*10+p2^^;
  writeln (a,' ',b);
end.
\end{lstlisting}
