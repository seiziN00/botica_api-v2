# app/scripts/set_no_farmacos_stock_cinco.py
"""
Pone stock = 5 y stock_minimo = 0 a productos no farmacéuticos.

Uso:
    python -m app.scripts.set_no_farmacos_stock_cinco
    python -m app.scripts.set_no_farmacos_stock_cinco --yes
"""

import argparse
from sqlmodel import Session, select

from app.db.session import engine
from app.models.lote import LoteModel
from app.models.producto import ProductoModel
from app.services.inventario_service import ajustar_stock

no_farmacos = {
    "jabón",
    "champú",
    "acondicionador",
    "pasta dental",
    "cepillo dental",
    "enjuague bucal",
    "hilo dental",
    "desodorante",
    "antitranspirante",
    "papel higiénico",
    "pañitos húmedos",
    "toallitas húmedas",
    "toallas sanitarias",
    "protectores diarios",
    "talco",
    "crema facial",
    "crema corporal",
    "bloqueador solar",
    "protector solar",
    "protector labial",
    "colonia",
    "perfume",
    "repelente",
    "rastrillo",
    "prestobarba",
    "maquinilla de afeitar",
    "espuma de afeitar",
    "gel de afeitar",
    "chicles",
    "caramelos",
    "alcohol",
    "algodón",
    "agua oxigenada",
    "agua destilada",
    "agua de azahar",
    "curita",
    "curitas",
    "venditas",
    "venda",
    "gasa",
    "esparadrapo",
    "cinta adhesiva médica",
    "mascarilla",
    "guantes",
    "jeringa",
    "bisturí",
    "aerocámara",
    "perilla",
    "cubrecalzado",
    "pañales",
    "biberón",
    "chupón",
    "chupete",
    "bolsa",
}


def producto_coincide(nombre: str) -> bool:
    nombre_lower = nombre.lower()
    for palabra in no_farmacos:
        if palabra in nombre_lower:
            return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pone stock = 5 y stock_minimo = 0 a productos no farmacéuticos"
    )
    parser.add_argument(
        "-y", "--yes", action="store_true", help="Ejecutar sin pedir confirmación"
    )
    args = parser.parse_args()

    with Session(engine) as session:
        productos = session.exec(select(ProductoModel)).all()
        productos_afectados = [p for p in productos if producto_coincide(p.producto)]

        if not productos_afectados:
            print("No se encontraron productos que coincidan con la lista.")
            return

        print(f"Productos encontrados: {len(productos_afectados)}")

        if not args.yes:
            confirm = input("\n¿Desea poner stock = 5 y stock_minimo = 0? (s/N): ").strip().lower()
            if confirm != "s":
                print("Operación cancelada.")
                return

        usuario_id = 1

        for prod in productos_afectados:
            # 1. Set stock_minimo = 0
            prod.stock_minimo = 0
            session.add(prod)

            # 2. Set stock = 5 en el lote principal (o crear uno si no existe)
            lote = session.exec(
                select(LoteModel).where(
                    LoteModel.producto_id == prod.id,
                    LoteModel.activo == True,  # noqa: E712
                )
            ).first()

            if lote:
                if lote.stock != 5:
                    ajustar_stock(
                        session,
                        lote_id=lote.id,
                        nuevo_stock=5,
                        motivo="Producto no farmacéutico - stock ajustado a 5",
                        usuario_id=usuario_id,
                    )
                    print(f"  {prod.producto}: stock {lote.stock} -> 5, stock_minimo {prod.stock_minimo} -> 0")
            else:
                # Crear lote inicial con stock 5
                lote = LoteModel(
                    producto_id=prod.id,
                    codigo="LOTE-INICIAL",
                    stock=5,
                    activo=True,
                )
                session.add(lote)
                session.flush()
                print(f"  {prod.producto}: lote creado con stock 5, stock_minimo -> 0")

        session.commit()
        print("\n¡Completado! Stock = 5 y stock_minimo = 0 en productos no farmacéuticos.")


if __name__ == "__main__":
    main()