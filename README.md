# harptabs-abc

Projeto Python para converter ficheiros de notacao harptabs para ABC.

O conversor foi desenhado para tablaturas simples de harmonica diatonica. Por omissao usa uma harmonica em C e a notacao comum:

- `4` ou `+4`: sopro no buraco 4
- `-4`: aspiracao no buraco 4
- `-3'`, `-3''`, `-3'''`: bends, descendo 1, 2 ou 3 semitons
- `|`: barra de compasso
- `z`: pausa
- sufixos de duracao ABC, por exemplo `4/2`, `-4/2`, `5`, `6:2`

## Exemplo

Cria um ficheiro `musica.harptab`:

```text
4 -4 5 -5 | 6 -6 -7 7
```

Converte para ABC a partir do checkout do projeto:

```powershell
$env:PYTHONPATH="src"
python -m harptabs_abc musica.harptab -o musica.abc --title "A minha musica"
```

Ou, depois de instalado em modo editavel:

```powershell
pip install -e .
harptabs-to-abc musica.harptab -o musica.abc
```

Tambem podes gerar um ficheiro MIDI a partir do ABC produzido:

```powershell
$env:PYTHONPATH="src"
python -m harptabs_abc musica.harptab -o musica.abc --midi musica.mid
```

Para abrir o MIDI no leitor configurado no sistema:

```powershell
$env:PYTHONPATH="src"
python -m harptabs_abc musica.harptab --midi musica.mid --play-midi
```

Se usares `--play-midi` sem `--midi`, o programa cria um `.mid` ao lado do ficheiro de entrada.

Tambem podes gerar MP3. Esta opcao sintetiza a melodia e usa `ffmpeg` para gravar o MP3, por isso o `ffmpeg` tem de estar instalado e disponivel no `PATH`:

```powershell
$env:PYTHONPATH="src"
python -m harptabs_abc musica.harptab -o musica.abc --mp3 musica.mp3
```

Exemplo direto com um ficheiro na pasta `examples`:

```powershell
$env:PYTHONPATH="src"
python -m harptabs_abc examples\anzol.harptab --mp3 examples\anzol.mp3
```

Saida ABC aproximada:

```abc
X:1
T:A minha musica
M:4/4
L:1/8
Q:1/4=100
K:C
c d e f | g a b c'
```

## Opcoes principais

```powershell
python -m harptabs_abc INPUT [-o OUTPUT] [--midi OUTPUT.mid] [--mp3 OUTPUT.mp3] [--play-midi] [--title TITULO] [--key C] [--meter 4/4] [--unit 1/8] [--tempo 100]
```

`--key` define a tonalidade da harmonica e tambem a tonalidade ABC emitida. O mapa base e transposto a partir de uma harmonica em C.

`--midi-program` permite escolher outro instrumento General MIDI. O valor por omissao e `22`, harmonica em General MIDI com numeracao zero-based.

## Executar testes

```powershell
python -m unittest
```

## Limites atuais

Este primeiro conversor foca-se em harptabs lineares. Ele nao tenta inferir ritmo a partir de letras, alinhamento visual ou metadados de paginas Harptabs. Para ritmos detalhados, coloca duracoes nos tokens, como `4:2` ou `-4/2`.
