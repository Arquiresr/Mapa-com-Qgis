programa
{
	
	funcao inicio()
	{
	real dinheiro = 0, resultado =0
	caracter opcao
	
	escreva("digite um valor\n")
	leia(dinheiro)
		menu()
		escreva("digite um numero:  \n")
		leia(opcao)

		escolha(opcao){
			caso 'e':
           resultado =  dinheiro * 0.15
           	escreva("valor final:",resultado)
			pare
			caso 'a':
			 resultado =  dinheiro * 0.10
			 	escreva("valor final:",resultado)
			 pare
			 caso 'p':
			 resultado =  dinheiro * 0.25
			 	escreva("valor final:",resultado)
			 pare
			 caso contrario:
			 	escreva("sem desconto:",dinheiro)
			 
			 
		}

		
	}

	funcao menu(){
		escreva("\n=======escolha===\n")
		escreva("\n e-estudante")
	     escreva("\n p-posentado")
		escreva("\n a-assalariado")
		escreva("\n=================\n")
	}
}
/* $$$ Portugol Studio $$$ 
 * 
 * Esta seção do arquivo guarda informações do Portugol Studio.
 * Você pode apagá-la se estiver utilizando outro editor.
 * 
 * @POSICAO-CURSOR = 171; 
 * @PONTOS-DE-PARADA = ;
 * @SIMBOLOS-INSPECIONADOS = {dinheiro, 6, 6, 8}-{resultado, 6, 20, 9}-{opcao, 7, 10, 5};
 * @FILTRO-ARVORE-TIPOS-DE-DADO = inteiro, real, logico, cadeia, caracter, vazio;
 * @FILTRO-ARVORE-TIPOS-DE-SIMBOLO = variavel, vetor, matriz, funcao;
 */