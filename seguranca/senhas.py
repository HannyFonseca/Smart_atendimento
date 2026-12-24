from pwdlib import PasswordHash


# Configuração do algoritmo de proteção
password_hash = PasswordHash.recommended()


def gerar_hash_senha(senha: str) -> str:
    """
    Gera um hash seguro para a senha do operador.
    """

    if not senha:
        raise ValueError("A senha não pode estar vazia.")

    return password_hash.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    """
    Verifica se a senha informada corresponde ao hash armazenado.
    """

    if not senha or not senha_hash:
        return False

    return password_hash.verify(senha, senha_hash)