programa
{
	
	funcao inicio()
	{
	real sal
		escreva("escreva o seu salario")
		leia(sal)
		Inss(sal)
		escreva("====================================================================\n")
		escreva("\nseu salrio liquido  é:", salL(sal),"\nslario bruto:", sal, "\n  inss: ", Inss(sal))
		escreva("\n====================================================================")
	}
	//calcular os descontos do insss e ir
	funcao real Inss(real sal){
		real desconto = 0 
		se(sal < 1500)
		desconto = sal * 0.08 
		senao 
		desconto = sal * 0.11 * 0.05
		
		retorne desconto
	}
	//salario liquido
	funcao real salL(real sal){
		retorne sal - Inss(sal)
	}
}
/* $$$ Portugol Studio $$$ 
 * 
 * Esta seção do arquivo guarda informações do Portugol Studio.
 * Você pode apagá-la se estiver utilizando outro editor.
 * 
 * @POSICAO-CURSOR = 95; 
 * @PONTOS-DE-PARADA = ;
 * @SIMBOLOS-INSPECIONADOS = ;
 * @FILTRO-ARVORE-TIPOS-DE-DADO = inteiro, real, logico, cadeia, caracter, vazio;
 * @FILTRO-ARVORE-TIPOS-DE-SIMBOLO = variavel, vetor, matriz, funcao;
 */